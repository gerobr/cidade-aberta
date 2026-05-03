"""Malha cicloviária do DF — SEMOB 2018 vs OpenStreetMap atual.

Read-only map view. Original tab from the v0.1 observatory, preserved during
the pivot to community reporting.
"""

from __future__ import annotations

import folium
import streamlit as st
import streamlit.components.v1 as components

import cidade_aberta.ingest.osm_ciclovias as osm_mod
import cidade_aberta.ingest.semob_ciclovias as semob_mod

# SEMOB tipologia codes → (label, color)
_SEMOB_TIPOLOGIA = {
    "CVIA": ("Ciclovia", "#2ecc71"),
    "CFAIXA": ("Ciclofaixa", "#3498db"),
    "CROTA": ("Ciclorrota", "#f39c12"),
    "CCOM": ("Ciclovia compartilhada", "#9b59b6"),
    "CPAR": ("Ciclovia de parque", "#1abc9c"),
}

# OSM tipologia full labels → color
_OSM_TIPOLOGIA = {
    "Ciclovia dedicada": "#2ecc71",
    "Ciclovia lateral": "#27ae60",
    "Ciclofaixa": "#3498db",
    "Ciclorrota compartilhada": "#f39c12",
    "Ciclorota": "#e67e22",
    "Travessia cicloviária": "#9b59b6",
    "Outro": "#95a5a6",
}

_COR_DEFAULT = "#95a5a6"


@st.cache_data(show_spinner="Carregando SEMOB 2018...")
def _load_semob():  # type: ignore[return]
    return semob_mod.parse(semob_mod.fetch())


@st.cache_data(show_spinner="Carregando OSM (dados atuais)...")
def _load_osm():  # type: ignore[return]
    try:
        return osm_mod.parse(osm_mod.fetch())
    except Exception:
        return None


def render() -> None:
    st.subheader("Malha Cicloviária do DF")

    fonte_sel = st.radio(
        "Fonte de dados",
        ["SEMOB/DF — set/2018 (oficial)", "OpenStreetMap — atual (colaborativo)"],
        horizontal=True,
    )
    use_osm = fonte_sel.startswith("OpenStreetMap")

    if use_osm:
        gdf_osm = _load_osm()
        if gdf_osm is None:
            st.warning("Overpass API indisponível no momento. Tente novamente em alguns minutos.")
            st.stop()
        st.caption("Fonte: OpenStreetMap via Overpass API · contribuidores OSM · licença ODbL 1.0")
        gdf = gdf_osm
        tipologia_map = {t: (t, c) for t, c in _OSM_TIPOLOGIA.items()}
        name_col = "nome"
        has_ra = False
    else:
        st.caption("Fonte: SEMOB/DF — Setembro 2018 · dados.df.gov.br")
        gdf = _load_semob()
        tipologia_map = _SEMOB_TIPOLOGIA
        name_col = "nome_trecho"
        has_ra = True

    # Comparison banner
    km_semob = _load_semob()["km"].sum()
    gdf_osm_banner = _load_osm()
    if gdf_osm_banner is not None:
        km_osm = gdf_osm_banner["km"].sum()
        delta_pct = (km_osm - km_semob) / km_semob * 100
        st.info(
            f"**Comparativo:** SEMOB 2018 = **{km_semob:.0f} km** · "
            f"OSM atual = **{km_osm:.0f} km** · "
            f"delta = **+{km_osm - km_semob:.0f} km** ({delta_pct:+.0f}%)"
        )
    else:
        st.info(f"**SEMOB 2018 = {km_semob:.0f} km** · OSM indisponível agora")

    # Filters
    col_f1, col_f2 = st.columns(2)
    tipos_disp = sorted(gdf["tipologia"].dropna().unique())
    tipos_sel = col_f2.multiselect(
        "Tipologia",
        tipos_disp,
        default=tipos_disp,
        format_func=lambda t: tipologia_map.get(t, (t,))[0],
    )

    if has_ra:
        todas_ras = sorted(gdf["ra"].dropna().unique())
        ras_sel = col_f1.multiselect("Região Administrativa", todas_ras, default=todas_ras)
        gdf_filt = gdf[gdf["ra"].isin(ras_sel) & gdf["tipologia"].isin(tipos_sel)]
    else:
        col_f1.caption("_(sem dado de RA no OSM)_")
        gdf_filt = gdf[gdf["tipologia"].isin(tipos_sel)]

    # KPIs
    col1, col2, col3 = st.columns(3)
    col1.metric("Trechos", f"{len(gdf_filt):,}")
    col2.metric("Extensão total", f"{gdf_filt['km'].sum():.1f} km")
    if has_ra:
        col3.metric("Regiões Administrativas", gdf_filt["ra"].nunique())
    else:
        col3.metric("Tipologias", gdf_filt["tipologia"].nunique())

    st.divider()

    if gdf_filt.empty:
        st.warning("Nenhum trecho com os filtros selecionados.")
    else:
        center = gdf_filt.geometry.unary_union.centroid
        m = folium.Map(location=[center.y, center.x], zoom_start=11, tiles="CartoDB positron")

        for _, row in gdf_filt.iterrows():
            entry = tipologia_map.get(row["tipologia"], (_COR_DEFAULT, _COR_DEFAULT))
            label, cor = entry if isinstance(entry, tuple) else (row["tipologia"], entry)
            if isinstance(cor, tuple):
                label, cor = _COR_DEFAULT, _COR_DEFAULT
            nome = row[name_col] or "sem nome"
            ra_txt = f"RA: {row['ra']}<br>" if has_ra else ""
            tooltip = f"<b>{nome}</b><br>Tipo: {label}<br>{ra_txt}Extensão: {row['km']:.2f} km"
            folium.GeoJson(
                row["geometry"].__geo_interface__,
                style_function=lambda _, c=cor: {"color": c, "weight": 3, "opacity": 0.8},
                tooltip=tooltip,
            ).add_to(m)

        components.html(m._repr_html_(), height=560)

        if use_osm:
            legend_items = "".join(
                f"<span style='margin-right:16px'>"
                f"<span style='color:{cor};font-size:20px'>&#9473;</span>&nbsp;{nome}"
                f"</span>"
                for nome, cor in _OSM_TIPOLOGIA.items()
            )
        else:
            legend_items = "".join(
                f"<span style='margin-right:16px'>"
                f"<span style='color:{cor};font-size:20px'>&#9473;</span>&nbsp;{nome}"
                f"</span>"
                for _, (nome, cor) in _SEMOB_TIPOLOGIA.items()
            )
        st.markdown(f"<div style='font-size:13px'>{legend_items}</div>", unsafe_allow_html=True)

    if has_ra:
        st.subheader("Extensão por Região Administrativa (km)")
        km_ra = (
            gdf_filt.groupby("ra")["km"]
            .sum()
            .round(1)
            .sort_values(ascending=False)
            .reset_index()
            .rename(columns={"ra": "Região Administrativa", "km": "km"})
        )
        st.dataframe(km_ra, use_container_width=True, hide_index=True)
    else:
        st.subheader("Extensão por Tipologia (km)")
        km_tipo = (
            gdf_filt.groupby("tipologia")["km"]
            .sum()
            .round(1)
            .sort_values(ascending=False)
            .reset_index()
            .rename(columns={"tipologia": "Tipologia", "km": "km"})
        )
        st.dataframe(km_tipo, use_container_width=True, hide_index=True)


# Streamlit page entrypoint when wired via st.navigation
render()
