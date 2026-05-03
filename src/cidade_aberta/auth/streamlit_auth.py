"""Streamlit + Supabase Auth helper.

Flow (passwordless magic link, default):
    1. `render_login_widget()` shows an email input. On submit, Supabase
       emails a magic link pointing back at APP_PUBLIC_URL.
    2. The link has `#access_token=...&refresh_token=...` in the URL fragment.
       Browsers do NOT send fragments to the server, so Streamlit can't see
       them directly. `_inject_hash_capture_js()` injects a small <script>
       that copies fragment params to `?at=…&rt=…` and reloads.
    3. On the next run, `consume_oauth_callback()` reads at/rt from
       `st.query_params`, attaches them to the Supabase client, stashes the
       resulting user in `st.session_state`, and clears query params.
    4. `current_user()` returns the cached user dict, or None.
    5. `logout()` clears the session and reruns.

Optional Google OAuth is supported via `render_login_widget(google=True)`
if you've configured the provider in Supabase Dashboard → Authentication.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast

import streamlit as st

from cidade_aberta.config import get_list, get_secret
from cidade_aberta.db.supabase_client import (
    clear_session,
    get_anon_client,
    set_user_session,
)

if TYPE_CHECKING:
    from supabase import Client


_USER_KEY = "_cidade_aberta_user"
_TOKENS_KEY = "_cidade_aberta_tokens"


# =============================================================================
# Public API
# =============================================================================
def current_user() -> dict[str, Any] | None:
    """Return the logged-in user dict, or None when anonymous."""
    consume_oauth_callback()  # safe noop if no callback in URL
    return st.session_state.get(_USER_KEY)


def is_moderator(user: dict[str, Any] | None = None) -> bool:
    """True if the user's email is in MODERATOR_EMAILS allowlist."""
    if user is None:
        user = current_user()
    if not user:
        return False
    email = (user.get("email") or "").lower()
    allowed = {e.lower() for e in get_list("MODERATOR_EMAILS")}
    return email in allowed


def require_login(message: str = "Faça login para continuar.") -> dict[str, Any]:
    """Returns the user dict, or stops the script with the login widget."""
    user = current_user()
    if user is None:
        st.info(message)
        render_login_widget()
        st.stop()
    return user


def logout() -> None:
    try:
        client = get_anon_client()
        clear_session(client)
    except Exception:
        pass
    st.session_state.pop(_USER_KEY, None)
    st.session_state.pop(_TOKENS_KEY, None)
    st.rerun()


def authenticated_client() -> Client:
    """Return an anon client with the current user's JWT attached.

    If the user is not logged in, the client is unauthenticated and any
    write will fail RLS. Callers should `require_login()` first.
    """
    client = get_anon_client()
    tokens = st.session_state.get(_TOKENS_KEY)
    if tokens:
        try:
            set_user_session(client, tokens["access_token"], tokens["refresh_token"])
        except Exception:
            # Token expired or invalidated; force re-login.
            st.session_state.pop(_USER_KEY, None)
            st.session_state.pop(_TOKENS_KEY, None)
    return client


# =============================================================================
# Login widget
# =============================================================================
def render_login_widget(*, google: bool = False) -> None:
    """Render the login UI (email magic link + optional Google button)."""
    redirect_to = get_secret("APP_PUBLIC_URL", "http://localhost:8501") or ""

    _inject_hash_capture_js()

    with st.container(border=True):
        st.markdown("### Entrar")
        st.caption(
            "Você só precisa logar para reportar um problema, comentar ou "
            "apoiar (👍). A leitura é livre e anônima."
        )

        if google and st.button("Continuar com Google", use_container_width=True):
            _start_google_oauth(redirect_to)

        with st.form("magic_link_form", clear_on_submit=True):
            email = st.text_input(
                "E-mail",
                placeholder="seu@email.com",
                label_visibility="collapsed",
            )
            submitted = st.form_submit_button("Enviar link de acesso", use_container_width=True)
            if submitted:
                _request_magic_link(email, redirect_to)


def _request_magic_link(email: str, redirect_to: str) -> None:
    email = (email or "").strip().lower()
    if "@" not in email or "." not in email:
        st.error("Informe um e-mail válido.")
        return
    try:
        client = get_anon_client()
        client.auth.sign_in_with_otp(
            {"email": email, "options": {"email_redirect_to": redirect_to}}
        )
        st.success(
            "Link enviado! Confira sua caixa de entrada e clique no link para entrar. "
            "Você pode fechar esta aba — o link abre o app já logado."
        )
    except Exception as exc:  # noqa: BLE001 — surface auth errors to user
        st.error(f"Falha ao enviar link: {exc}")


def _start_google_oauth(redirect_to: str) -> None:
    try:
        client = get_anon_client()
        # `skip_browser_redirect` isn't in supabase-py's TypedDict but is honored
        # by the underlying gotrue client; cast to bypass the strict-types check.
        oauth_args = cast(
            "Any",
            {
                "provider": "google",
                "options": {
                    "redirect_to": redirect_to,
                    "skip_browser_redirect": True,
                },
            },
        )
        res = client.auth.sign_in_with_oauth(oauth_args)
        url = getattr(res, "url", None) or res.get("url") if isinstance(res, dict) else None
        if not url:
            st.error("Não foi possível iniciar o login com Google.")
            return
        # Open in same tab so we land back at APP_PUBLIC_URL with hash tokens.
        st.markdown(
            f'<meta http-equiv="refresh" content="0; url={url}">',
            unsafe_allow_html=True,
        )
        st.link_button("Continuar para o Google", url, use_container_width=True)
    except Exception as exc:  # noqa: BLE001
        st.error(f"Falha ao iniciar OAuth: {exc}")


# =============================================================================
# OAuth callback handling
# =============================================================================
def consume_oauth_callback() -> None:
    """If the URL has at/rt query params (from our JS bridge), use them."""
    if _USER_KEY in st.session_state:
        return
    qp = st.query_params
    at = qp.get("at")
    rt = qp.get("rt")
    if not at or not rt:
        return
    try:
        client = get_anon_client()
        set_user_session(client, at, rt)
        user_resp = client.auth.get_user()
        user = getattr(user_resp, "user", None) or user_resp
        if user is not None:
            st.session_state[_USER_KEY] = _user_to_dict(user)
            st.session_state[_TOKENS_KEY] = {"access_token": at, "refresh_token": rt}
    except Exception as exc:  # noqa: BLE001
        st.warning(f"Sessão expirada ou inválida: {exc}")
    finally:
        # Strip auth tokens from the URL (don't want them in browser history).
        for k in ("at", "rt"):
            if k in qp:
                del qp[k]


def _user_to_dict(user: Any) -> dict[str, Any]:
    if isinstance(user, dict):
        return user
    # Pydantic-style model (gotrue)
    for attr in ("model_dump", "dict"):
        fn = getattr(user, attr, None)
        if callable(fn):
            return cast(dict[str, Any], fn())
    return {
        "id": getattr(user, "id", None),
        "email": getattr(user, "email", None),
        "user_metadata": getattr(user, "user_metadata", {}) or {},
    }


def _inject_hash_capture_js() -> None:
    """Insert a JS snippet that converts URL hash tokens to query params.

    Supabase's redirect adds tokens after `#`. The fragment isn't sent to
    the server, so we copy what we need (`access_token`, `refresh_token`)
    into query params and reload — at which point Streamlit can read them.
    """
    js = """
    <script>
    (function() {
        if (!window.location.hash || window.location.hash.length < 2) return;
        const params = new URLSearchParams(window.location.hash.substring(1));
        const at = params.get("access_token");
        const rt = params.get("refresh_token");
        if (!at || !rt) return;
        const url = new URL(window.location.href);
        url.searchParams.set("at", at);
        url.searchParams.set("rt", rt);
        url.hash = "";
        window.history.replaceState({}, "", url.toString());
        window.location.reload();
    })();
    </script>
    """
    st.components.v1.html(js, height=0)


__all__ = [
    "authenticated_client",
    "consume_oauth_callback",
    "current_user",
    "is_moderator",
    "logout",
    "render_login_widget",
    "require_login",
]
