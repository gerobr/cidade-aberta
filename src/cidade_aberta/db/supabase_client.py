"""Supabase client factory.

Two roles:
- `get_anon_client()`  — anon key, respects RLS. Used by the Streamlit app.
- `get_service_client()` — service role key, bypasses RLS. Reserved for
  trusted server-side moderation scripts; never exposed to the browser.

Clients are cached per-process. Re-authentication (e.g. setting the user JWT
on the anon client after login) is done via `set_user_session()`.
"""

from __future__ import annotations

import contextlib
from functools import lru_cache
from typing import TYPE_CHECKING

from cidade_aberta.config import require_secret

if TYPE_CHECKING:
    from supabase import Client


@lru_cache(maxsize=1)
def get_anon_client() -> Client:
    """Return a process-wide Supabase client using the anon key."""
    from supabase import create_client

    url = require_secret("SUPABASE_URL")
    key = require_secret("SUPABASE_ANON_KEY")
    return create_client(url, key)


@lru_cache(maxsize=1)
def get_service_client() -> Client:
    """Return a Supabase client with the service role key (bypasses RLS).

    Use only in server-side moderation/admin scripts. Never instantiate from
    code paths that run in the browser or accept user input directly.
    """
    from supabase import create_client

    url = require_secret("SUPABASE_URL")
    key = require_secret("SUPABASE_SERVICE_KEY")
    return create_client(url, key)


def set_user_session(client: Client, access_token: str, refresh_token: str) -> None:
    """Attach a logged-in user's JWT to an anon client.

    After this, all queries through `client` run as that user — RLS policies
    that check `auth.uid()` will pass for rows the user owns.
    """
    client.auth.set_session(access_token, refresh_token)


def clear_session(client: Client) -> None:
    """Clear any user JWT from the client (revert to anon)."""
    # sign_out throws when no session is set; harmless either way.
    with contextlib.suppress(Exception):
        client.auth.sign_out()
