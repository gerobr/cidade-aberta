"""Centralized config / secrets loading.

Reads from `st.secrets` first (Streamlit Community Cloud, local secrets.toml),
then falls back to environment variables (CLI scripts, ingest jobs).

This keeps the app working in both contexts without duplicating logic.
"""

from __future__ import annotations

import os
from functools import lru_cache


def _streamlit_secrets() -> dict[str, str]:
    """Return st.secrets as a plain dict, or empty dict outside Streamlit."""
    try:
        import streamlit as st
    except ImportError:
        return {}

    try:
        # st.secrets behaves like a Mapping; copying to dict isolates us from
        # Streamlit's lazy-loading exceptions when no secrets file exists.
        return {k: str(v) for k, v in st.secrets.items()}
    except Exception:
        return {}


@lru_cache(maxsize=1)
def _all_secrets() -> dict[str, str]:
    merged = dict(os.environ)
    merged.update(_streamlit_secrets())  # st.secrets overrides env when both set
    return merged


def get_secret(key: str, default: str | None = None) -> str | None:
    """Look up a secret by key. Returns `default` (None) when absent or empty."""
    val = _all_secrets().get(key, default)
    if val is None or val == "":
        return default
    return val


def require_secret(key: str) -> str:
    """Like `get_secret` but raises if the value is missing/empty."""
    val = get_secret(key)
    if not val:
        raise RuntimeError(
            f"Missing required secret '{key}'. "
            f"Set it in .env, .streamlit/secrets.toml, or the deploy host."
        )
    return val


def get_bool(key: str, default: bool = False) -> bool:
    """Parse a boolean-ish secret. '1', 'true', 'yes' → True (case-insensitive)."""
    val = get_secret(key)
    if val is None:
        return default
    return val.strip().lower() in {"1", "true", "yes", "on"}


def get_list(key: str) -> list[str]:
    """Parse a comma-separated list secret; returns [] when absent."""
    val = get_secret(key)
    if not val:
        return []
    return [item.strip() for item in val.split(",") if item.strip()]
