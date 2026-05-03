"""Cidade Aberta — Streamlit entry point.

Uses the modern `st.navigation` API (Streamlit ≥ 1.36) so that the sidebar
labels can be controlled explicitly. Pages live under `app/views/` to avoid
the implicit auto-discovery of a `pages/` directory.
"""

from __future__ import annotations

from pathlib import Path

import streamlit as st

st.set_page_config(
    page_title="Cidade Aberta",
    page_icon="🏙️",
    layout="wide",
)

VIEWS = Path(__file__).parent / "views"

pg = st.navigation(
    [
        st.Page(
            VIEWS / "reportar.py",
            title="Reportar problema",
            icon="📍",
            default=True,
            url_path="reportar",
        ),
        st.Page(
            VIEWS / "ciclovias.py",
            title="Malha cicloviária",
            icon="🚲",
            url_path="ciclovias",
        ),
        st.Page(
            VIEWS / "promessas.py",
            title="Promessas vs. realidade",
            icon="📋",
            url_path="promessas",
        ),
    ],
    position="sidebar",
)

with st.sidebar:
    st.markdown("# Cidade Aberta")
    st.caption("Observatório de mobilidade urbana do DF")

pg.run()
