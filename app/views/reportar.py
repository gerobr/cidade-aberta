"""Reportar problema — community problem-reporting map.

Three modes (selected by query params + session state):
- list view: map of existing reports + filters + recent list (default)
- submit:    a "pending pin" in session_state shows the form below the map
- detail:    `?report=<id>` shows full report, comments, upvote, owner updates
"""

from __future__ import annotations

import logging
import threading
from typing import Any

import streamlit as st
import streamlit.components.v1 as components

from cidade_aberta.auth.streamlit_auth import (
    authenticated_client,
    current_user,
    is_moderator,
    logout,
    render_login_widget,
)
from cidade_aberta.db.reports import (
    CATEGORIES,
    CATEGORY_COLORS,
    CATEGORY_LABELS,
    STATUS_LABELS,
    STATUSES,
    NewReport,
    Report,
    add_comment,
    add_update,
    create_report,
    get_report,
    has_upvoted,
    list_comments,
    list_reports,
    list_updates,
    reports_in_last_hour,
    set_status,
    toggle_upvote,
    upload_photo,
)
from cidade_aberta.db.supabase_client import get_anon_client
from cidade_aberta.viz.interactive_map import (
    build_map,
    render_interactive_map,
    render_legend,
)

log = logging.getLogger(__name__)


# =============================================================================
# Top-level dispatcher
# =============================================================================
def render() -> None:
    _render_user_strip()

    rid = st.query_params.get("report")
    if rid:
        _render_detail(rid)
    else:
        _render_map_and_form()


def _render_user_strip() -> None:
    user = current_user()
    cols = st.columns([5, 2])
    with cols[1]:
        if user:
            email = user.get("email") or user.get("id", "")
            st.caption(f"Logado: **{email}**")
            if st.button("Sair", key="logout_btn"):
                logout()
        else:
            with st.popover("Entrar / cadastrar"):
                render_login_widget()


# =============================================================================
# List + map + submit form
# =============================================================================
def _render_map_and_form() -> None:
    st.title("📍 Mapa cidadão")
    st.caption(
        "Clique no mapa para reportar um problema de mobilidade urbana. "
        "Outros cidadãos podem apoiar (👍) e comentar. Reports podem ser "
        "publicados nas redes sociais do Cidade Aberta para amplificar."
    )

    client = get_anon_client()  # public read

    # Filters
    f_col1, f_col2 = st.columns(2)
    cat_filter = f_col1.multiselect(
        "Categoria",
        list(CATEGORIES),
        format_func=lambda c: CATEGORY_LABELS.get(c, c),
    )
    status_filter = f_col2.multiselect(
        "Status",
        list(STATUSES),
        default=["aberto", "em_verificacao"],
        format_func=lambda s: STATUS_LABELS.get(s, s),
    )

    try:
        reports = list_reports(client, limit=500)
    except Exception as exc:  # noqa: BLE001
        st.error(
            f"Falha ao carregar reports: {exc}.\n\n"
            "Verifique se SUPABASE_URL/SUPABASE_ANON_KEY estão configurados "
            "em .streamlit/secrets.toml ou nos secrets do Streamlit Cloud."
        )
        return

    filtered = [
        r
        for r in reports
        if (not cat_filter or r.get("category") in cat_filter)
        and (not status_filter or r.get("status") in status_filter)
    ]

    pending = st.session_state.get("pending_pin")
    state = render_interactive_map(filtered, pending_pin=pending)

    # Capture click → store as pending pin and rerun.
    if state and state.get("last_clicked"):
        clk = state["last_clicked"]
        new_pin = (clk["lat"], clk["lng"])
        if pending != new_pin:
            st.session_state["pending_pin"] = new_pin
            st.rerun()

    render_legend()

    if pending:
        _render_submit_form(pending)
    else:
        st.info("👇 Clique no mapa onde está o problema para começar a reportá-lo.")

    st.divider()
    st.subheader(f"{len(filtered)} report(s) na visão atual")
    if not filtered:
        st.write("Nenhum report ainda. Seja a primeira pessoa a contribuir.")
        return
    for r in filtered[:50]:
        _render_report_card(r)


def _render_submit_form(pending: tuple[float, float]) -> None:
    st.divider()
    st.subheader("Reportar problema neste local")
    st.caption(f"📍 Lat {pending[0]:.5f}, Lng {pending[1]:.5f}")

    user = current_user()
    if not user:
        st.warning("Faça login para enviar seu report. Anônimo pra ler, login pra agir.")
        render_login_widget()
        if st.button("Cancelar (apagar pin)", key="cancel_pin_anon"):
            st.session_state.pop("pending_pin", None)
            st.rerun()
        return

    client = authenticated_client()
    try:
        recent = reports_in_last_hour(client, user["id"])
    except Exception:
        recent = 0
    if recent >= 3:
        st.error("Limite de 3 reports por hora atingido. Tente novamente em alguns minutos.")
        if st.button("Apagar pin", key="cancel_pin_rl"):
            st.session_state.pop("pending_pin", None)
            st.rerun()
        return

    default_name = (
        (user.get("user_metadata") or {}).get("full_name")
        or (user.get("email") or "").split("@")[0]
        or "Cidadão"
    )

    with st.form("new_report_form", clear_on_submit=False):
        c1, c2 = st.columns(2)
        category = c1.selectbox(
            "Categoria",
            list(CATEGORIES),
            format_func=lambda c: CATEGORY_LABELS[c],
        )
        display_name = c2.text_input("Como aparecer", value=default_name, max_chars=80)
        title = st.text_input(
            "Resumo (até 120 caracteres)",
            placeholder="Ex.: Buraco fundo na ciclovia da Asa Sul",
            max_chars=120,
        )
        description = st.text_area(
            "Descrição (até 2000 caracteres)",
            placeholder="O que aconteceu? Há quanto tempo? Há registro/protocolo?",
            max_chars=2000,
            height=140,
        )
        photo = st.file_uploader(
            "Foto (opcional, até 5 MB) — evite mostrar rostos e placas",
            type=["jpg", "jpeg", "png", "webp"],
            accept_multiple_files=False,
        )
        share_social = st.checkbox(
            "Permitir publicar nas redes sociais do Cidade Aberta",
            value=True,
            help=(
                "Postamos o report (com foto e local) nas contas oficiais do "
                "projeto, em tom factual."
            ),
        )

        b1, b2 = st.columns([1, 1])
        submitted = b1.form_submit_button("Enviar report", use_container_width=True)
        cancelled = b2.form_submit_button("Cancelar", use_container_width=True)

    if cancelled:
        st.session_state.pop("pending_pin", None)
        st.rerun()

    if not submitted:
        return

    # Validation
    if len(title.strip()) < 4:
        st.error("Título precisa ter pelo menos 4 caracteres.")
        return
    if len(description.strip()) < 10:
        st.error("Descrição precisa ter pelo menos 10 caracteres.")
        return

    # Upload photo (best-effort)
    photo_url: str | None = None
    photo_bytes: bytes | None = None
    if photo is not None:
        try:
            photo_bytes = photo.getvalue()
            photo_url = upload_photo(client, user_id=user["id"], image_bytes=photo_bytes)
        except Exception as exc:  # noqa: BLE001
            st.warning(f"Foto não pôde ser enviada: {exc}. Seguindo sem foto.")

    # Insert report
    try:
        new = NewReport(
            user_id=user["id"],
            reporter_display_name=display_name,
            lat=pending[0],
            lng=pending[1],
            category=category,
            title=title,
            description=description,
            photo_url=photo_url,
        )
        report_row = create_report(client, new)
    except Exception as exc:  # noqa: BLE001
        st.error(f"Falha ao salvar: {exc}")
        return

    # Async social broadcast
    if share_social:
        _broadcast_async(report_row, photo_bytes)

    st.session_state.pop("pending_pin", None)
    st.success("Report enviado! Obrigado por contribuir 💚")
    st.balloons()
    st.query_params["report"] = report_row["id"]
    st.rerun()


def _render_report_card(r: Report) -> None:
    cat = r.get("category", "outro")
    color = CATEGORY_COLORS.get(cat, "#7f8c8d")
    title = r.get("title") or "(sem título)"
    rid = r["id"]

    with st.container(border=True):
        col_l, col_r = st.columns([5, 1])
        with col_l:
            st.markdown(
                f"<div style='font-size:11px;color:#666'>"
                f"<span style='display:inline-block;width:10px;height:10px;"
                f"background:{color};border-radius:50%;margin-right:5px;"
                f"vertical-align:middle'></span>"
                f"{CATEGORY_LABELS.get(cat, cat)} · "
                f"{STATUS_LABELS.get(r.get('status', 'aberto'), 'Aberto')} · "
                f"por {r.get('reporter_display_name', 'anônimo')}"
                f"</div>"
                f"<div style='font-weight:600;font-size:15px;margin:4px 0;color:#222'>"
                f"{title}</div>"
                f"<div style='font-size:13px;color:#555'>"
                f"👍 {r.get('upvote_count', 0)} · 💬 {r.get('comment_count', 0)}"
                f"</div>",
                unsafe_allow_html=True,
            )
        with col_r:
            st.link_button("Ver →", url=f"?report={rid}", use_container_width=True)


# =============================================================================
# Detail view (?report=<id>)
# =============================================================================
def _render_detail(rid: str) -> None:
    client = get_anon_client()
    try:
        r = get_report(client, rid)
    except Exception as exc:  # noqa: BLE001
        st.error(f"Falha ao carregar report: {exc}")
        return
    if not r:
        st.error("Report não encontrado.")
        st.link_button("Voltar ao mapa", url="?")
        return

    user = current_user()
    cat = r.get("category", "outro")
    color = CATEGORY_COLORS.get(cat, "#7f8c8d")

    st.link_button("← Voltar ao mapa", url="?")
    st.title(r.get("title") or "(sem título)")
    st.markdown(
        f"<div style='font-size:12px;color:#666;margin-bottom:8px'>"
        f"<span style='display:inline-block;width:10px;height:10px;"
        f"background:{color};border-radius:50%;margin-right:5px;"
        f"vertical-align:middle'></span>"
        f"{CATEGORY_LABELS.get(cat, cat)} · "
        f"{STATUS_LABELS.get(r.get('status', 'aberto'), 'Aberto')} · "
        f"por {r.get('reporter_display_name', 'anônimo')} · "
        f"{(r.get('created_at') or '')[:10]}"
        f"</div>",
        unsafe_allow_html=True,
    )

    if r.get("photo_url"):
        st.image(r["photo_url"], use_container_width=True)

    st.markdown(r.get("description", ""))

    # Mini map centered on the report
    m = build_map([r], center=(r["lat"], r["lng"]), zoom=15)
    components.html(m._repr_html_(), height=320)

    # Social-media linkbacks (skip dry-run sentinels)
    links: list[str] = []
    bsky_uri = r.get("bsky_post_uri") or ""
    if bsky_uri and not bsky_uri.startswith("dryrun://"):
        # at://did:plc:.../app.bsky.feed.post/<rkey>  →  bsky.app/profile/<did>/post/<rkey>
        try:
            parts = bsky_uri.replace("at://", "").split("/")
            if len(parts) >= 3:
                links.append(f"[Bluesky](https://bsky.app/profile/{parts[0]}/post/{parts[2]})")
        except Exception:
            pass
    masto_url = r.get("mastodon_post_url") or ""
    if masto_url and not masto_url.startswith("dryrun://"):
        links.append(f"[Mastodon]({masto_url})")
    if links:
        st.caption("📣 Compartilhado em: " + " · ".join(links))

    st.divider()

    # Engagement: upvote
    if user:
        client_auth = authenticated_client()
        try:
            already = has_upvoted(client_auth, report_id=rid, user_id=user["id"])
        except Exception:
            already = False
        label = "✅ Você apoia" if already else "👍 Apoiar"
        if st.button(
            f"{label} ({r.get('upvote_count', 0)})", use_container_width=True, key="upvote"
        ):
            try:
                toggle_upvote(client_auth, report_id=rid, user_id=user["id"])
                st.rerun()
            except Exception as exc:  # noqa: BLE001
                st.error(f"Falha ao apoiar: {exc}")
    else:
        st.button(
            f"👍 Apoiar ({r.get('upvote_count', 0)}) — entre para apoiar",
            disabled=True,
            use_container_width=True,
            key="upvote_disabled",
        )

    # Reporter status updates timeline
    try:
        updates = list_updates(client, rid)
    except Exception:
        updates = []
    if updates:
        st.subheader("Atualizações do reporter")
        for upd in updates:
            with st.container(border=True):
                ts = (upd.get("created_at") or "")[:16]
                sc = upd.get("status_change")
                sc_label = f" · status → {STATUS_LABELS.get(sc, sc)}" if sc else ""
                st.caption(f"{ts}{sc_label}")
                st.markdown(upd.get("body", ""))

    # Owner can post updates
    if user and user["id"] == r.get("user_id"):
        with (
            st.expander("Postar atualização (você é o autor)"),
            st.form("update_form", clear_on_submit=True),
        ):
            body = st.text_area("Mensagem", height=80)
            new_status = st.selectbox(
                "Mudar status para",
                ["(manter)", *STATUSES],
                format_func=lambda s: STATUS_LABELS.get(s, s) if s != "(manter)" else "(manter)",
            )
            if st.form_submit_button("Postar atualização"):
                if len(body.strip()) < 4:
                    st.error("Mensagem muito curta.")
                else:
                    try:
                        sc = None if new_status == "(manter)" else new_status
                        add_update(
                            authenticated_client(),
                            report_id=rid,
                            user_id=user["id"],
                            body=body,
                            status_change=sc,
                        )
                        st.success("Atualização postada.")
                        st.rerun()
                    except Exception as exc:  # noqa: BLE001
                        st.error(f"Falha: {exc}")

    # Moderator override (status only)
    if user and is_moderator(user) and user["id"] != r.get("user_id"):
        with st.expander("[mod] mudar status"):
            mod_status = st.selectbox(
                "Status",
                list(STATUSES),
                format_func=lambda s: STATUS_LABELS.get(s, s),
                key="mod_status",
            )
            if st.button("Aplicar (moderador)", key="mod_apply"):
                try:
                    set_status(authenticated_client(), rid, mod_status)
                    st.rerun()
                except Exception as exc:  # noqa: BLE001
                    st.error(f"Falha: {exc}")

    # Comments
    st.divider()
    st.subheader(f"Comentários ({r.get('comment_count', 0)})")
    try:
        comments = list_comments(client, rid)
    except Exception:
        comments = []
    for c in comments:
        with st.container(border=True):
            st.caption((c.get("created_at") or "")[:16])
            st.markdown(c.get("comment_body", ""))

    if user:
        with st.form("comment_form", clear_on_submit=True):
            body = st.text_area(
                "Comentar",
                height=80,
                label_visibility="collapsed",
                placeholder="Escreva um comentário...",
            )
            if st.form_submit_button("Enviar comentário"):
                if not body.strip():
                    st.error("Comentário vazio.")
                else:
                    try:
                        add_comment(
                            authenticated_client(),
                            report_id=rid,
                            user_id=user["id"],
                            body=body,
                        )
                        st.success("Comentário enviado.")
                        st.rerun()
                    except Exception as exc:  # noqa: BLE001
                        st.error(f"Falha: {exc}")
    else:
        st.info("Faça login para comentar.")
        render_login_widget()


# =============================================================================
# Async social broadcast (daemon thread, fire-and-forget)
# =============================================================================
def _broadcast_async(report: Report, photo_bytes: bytes | None) -> None:
    tokens = st.session_state.get("_cidade_aberta_tokens")
    if not tokens:
        return

    def _job(
        report: Report = report,
        photo_bytes: bytes | None = photo_bytes,
        tokens: dict[str, Any] = tokens,
    ) -> None:
        try:
            from cidade_aberta.db.reports import update_social_links
            from cidade_aberta.db.supabase_client import (
                get_anon_client,
                set_user_session,
            )
            from cidade_aberta.social import broadcast_report

            uris = broadcast_report(report, photo_bytes=photo_bytes)
            if not (uris.get("bsky_post_uri") or uris.get("mastodon_post_url")):
                return
            client = get_anon_client()
            set_user_session(client, tokens["access_token"], tokens["refresh_token"])
            update_social_links(
                client,
                report["id"],
                bsky_post_uri=uris.get("bsky_post_uri") or None,
                mastodon_post_url=uris.get("mastodon_post_url") or None,
            )
        except Exception:
            log.exception("social broadcast failed")

    threading.Thread(target=_job, daemon=True).start()


# Streamlit page entrypoint
render()
