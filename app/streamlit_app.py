"""Streamlit app for Cidade Aberta dashboard."""

import folium
import streamlit as st
import streamlit.components.v1 as components

from cidade_aberta.ingest.semob_ciclovias import fetch, parse

st.set_page_config(
    page_title="Cidade Aberta",
    page_icon="🚲",
    layout="wide",
)

# Tipologia labels and colors
_TIPOLOGIA = {
    "CVIA": ("Ciclovia", "#2ecc71"),
    "CFAIXA": ("Ciclofaixa", "#3498db"),
    "CROTA": ("Ciclorrota", "#f39c12"),
    "CCOM": ("Ciclovia compartilhada", "#9b59b6"),
    "CPAR": ("Ciclovia de parque", "#1abc9c"),
}
_COR_DEFAULT = "#95a5a6"


@st.cache_data(show_spinner="Carregando malha cicloviária...")
def load_data():  # type: ignore[return]
    path = fetch()
    return parse(path)


st.title("Cidade Aberta — Malha Cicloviária do DF")
st.caption("Dados: SEMOB/DF — Setembro 2018 · Fonte: dados.df.gov.br")

gdf = load_data()

# --- Sidebar filters ---
st.sidebar.header("Filtros")

todas_ras = sorted(gdf["ra"].dropna().unique())
ras_sel = st.sidebar.multiselect("Região Administrativa", todas_ras, default=todas_ras)

tipos_disp = sorted(gdf["tipologia"].dropna().unique())
tipos_sel = st.sidebar.multiselect(
    "Tipologia",
    tipos_disp,
    default=tipos_disp,
    format_func=lambda t: _TIPOLOGIA.get(t, (t,))[0],
)

gdf_filt = gdf[gdf["ra"].isin(ras_sel) & gdf["tipologia"].isin(tipos_sel)]

# --- KPIs ---
col1, col2, col3 = st.columns(3)
col1.metric("Trechos", f"{len(gdf_filt):,}")
col2.metric("Extensão total", f"{gdf_filt['km'].sum():.1f} km")
col3.metric("Regiões Administrativas", gdf_filt["ra"].nunique())

st.divider()

# --- Map ---
if gdf_filt.empty:
    st.warning("Nenhum trecho com os filtros selecionados.")
else:
    center = gdf_filt.geometry.unary_union.centroid
    m = folium.Map(location=[center.y, center.x], zoom_start=11, tiles="CartoDB positron")

    for _, row in gdf_filt.iterrows():
        label, cor = _TIPOLOGIA.get(row["tipologia"], (_COR_DEFAULT, _COR_DEFAULT))
        if isinstance(label, tuple):
            label, cor = _COR_DEFAULT, _COR_DEFAULT
        tooltip = (
            f"<b>{row['nome_trecho'] or 'sem nome'}</b><br>"
            f"Tipo: {label}<br>"
            f"RA: {row['ra']}<br>"
            f"Extensão: {row['km']:.2f} km"
        )
        folium.GeoJson(
            row["geometry"].__geo_interface__,
            style_function=lambda _, c=cor: {"color": c, "weight": 3, "opacity": 0.8},
            tooltip=tooltip,
        ).add_to(m)

    components.html(m._repr_html_(), height=580)

    legend_items = "".join(
        f"<span style='margin-right:16px'>"
        f"<span style='color:{cor};font-size:20px'>&#9473;</span>&nbsp;{nome}"
        f"</span>"
        for _, (nome, cor) in _TIPOLOGIA.items()
    )
    st.markdown(f"<div style='font-size:13px'>{legend_items}</div>", unsafe_allow_html=True)

# --- Breakdown by RA ---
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
