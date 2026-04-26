"""Streamlit app for Cidade Aberta dashboard."""

import json

import folium
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from cidade_aberta.ingest.semob_ciclovias import fetch, parse
from cidade_aberta.paths import DATA_PROCESSED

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

_TEMA_LABEL = {
    "ciclovia": "Ciclovia",
    "bicicletário": "Bicicletário",
    "bicicleta compartilhada": "Bicicleta compartilhada",
    "metrô": "Metrô",
    "VLT": "VLT",
    "BRT": "BRT",
    "ônibus": "Ônibus",
    "tarifa": "Tarifa",
    "integração modal": "Integração modal",
    "mobilidade ativa": "Mobilidade ativa",
    "pedestre": "Pedestre",
    "gestão do transporte": "Gestão do transporte",
    "transporte público": "Transporte público",
    "planejamento": "Planejamento",
    "descarbonização": "Descarbonização",
}

_COR_CANDIDATO = {
    "Ibaneis Rocha": "#2980b9",
    "Leandro Grass": "#27ae60",
}


@st.cache_data(show_spinner="Carregando malha cicloviária...")
def load_ciclovias():  # type: ignore[return]
    return parse(fetch())


@st.cache_data
def load_promessas() -> dict:  # type: ignore[return]
    path = DATA_PROCESSED / "tse" / "promessas_mobilidade.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text())


st.title("Cidade Aberta")
st.caption("Observatório de mobilidade urbana do Distrito Federal")

tab_mapa, tab_promessas = st.tabs(["🗺️ Malha Cicloviária", "📋 Promessas vs. Realidade"])

# ──────────────────────────────────────────────
# TAB 1 — MAPA
# ──────────────────────────────────────────────
with tab_mapa:
    st.subheader("Malha Cicloviária do DF")
    st.caption("Fonte: SEMOB/DF — Setembro 2018 · dados.df.gov.br")

    gdf = load_ciclovias()

    col_f1, col_f2 = st.columns(2)
    todas_ras = sorted(gdf["ra"].dropna().unique())
    ras_sel = col_f1.multiselect("Região Administrativa", todas_ras, default=todas_ras)
    tipos_disp = sorted(gdf["tipologia"].dropna().unique())
    tipos_sel = col_f2.multiselect(
        "Tipologia",
        tipos_disp,
        default=tipos_disp,
        format_func=lambda t: _TIPOLOGIA.get(t, (t,))[0],
    )

    gdf_filt = gdf[gdf["ra"].isin(ras_sel) & gdf["tipologia"].isin(tipos_sel)]

    col1, col2, col3 = st.columns(3)
    col1.metric("Trechos", f"{len(gdf_filt):,}")
    col2.metric("Extensão total", f"{gdf_filt['km'].sum():.1f} km")
    col3.metric("Regiões Administrativas", gdf_filt["ra"].nunique())

    st.divider()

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

        components.html(m._repr_html_(), height=560)

        legend_items = "".join(
            f"<span style='margin-right:16px'>"
            f"<span style='color:{cor};font-size:20px'>&#9473;</span>&nbsp;{nome}"
            f"</span>"
            for _, (nome, cor) in _TIPOLOGIA.items()
        )
        st.markdown(f"<div style='font-size:13px'>{legend_items}</div>", unsafe_allow_html=True)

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

# ──────────────────────────────────────────────
# TAB 2 — PROMESSAS VS. REALIDADE
# ──────────────────────────────────────────────
with tab_promessas:
    st.subheader("Promessas de Mobilidade — GDF 2022")
    st.caption(
        "Fonte: Planos de governo TSE 2022 · Extração assistida por IA — requer revisão humana"
    )

    promessas = load_promessas()
    if not promessas:
        st.warning("Arquivo de promessas não encontrado em data/interim/tse/.")
        st.stop()

    # KM baseline (2018 shapefile)
    gdf_all = load_ciclovias()
    km_baseline = gdf_all["km"].sum()

    # Ciclovia highlight
    st.info(
        f"**Baseline cicloviário (set/2018):** {km_baseline:.0f} km mapeados pela SEMOB. "
        "Ibaneis cita 200 km como rede existente na época do plano (2022)."
    )

    # Flatten promises into a DataFrame
    rows = []
    for candidato, lista in promessas.items():
        for p in lista:
            rows.append(
                {
                    "candidato": candidato,
                    "tema": _TEMA_LABEL.get(p["tema"], p["tema"]),
                    "descricao": p["descricao"],
                    "meta_quantitativa": p.get("meta_quantitativa") or "—",
                    "prazo": p.get("prazo") or "—",
                    "trecho_original": p.get("trecho_original", ""),
                }
            )
    df = pd.DataFrame(rows)

    # Filters
    col_f1, col_f2 = st.columns(2)
    candidatos = sorted(df["candidato"].unique())
    cand_sel = col_f1.multiselect("Candidato", candidatos, default=candidatos)
    temas = sorted(df["tema"].unique())
    temas_sel = col_f2.multiselect("Tema", temas, default=temas)

    df_filt = df[df["candidato"].isin(cand_sel) & df["tema"].isin(temas_sel)]

    # Count per candidate
    col1, col2 = st.columns(2)
    for col, cand in zip([col1, col2], candidatos, strict=False):
        n = len(df_filt[df_filt["candidato"] == cand])
        cor = _COR_CANDIDATO.get(cand, "#666")
        col.markdown(
            f"<div style='padding:12px;border-left:4px solid {cor};background:#f8f9fa'>"
            f"<b style='color:{cor}'>{cand}</b><br>{n} promessa(s) filtrada(s)"
            f"</div>",
            unsafe_allow_html=True,
        )

    st.divider()

    # Table
    st.dataframe(
        df_filt[["candidato", "tema", "descricao", "meta_quantitativa", "prazo"]],
        use_container_width=True,
        hide_index=True,
        column_config={
            "candidato": st.column_config.TextColumn("Candidato", width=140),
            "tema": st.column_config.TextColumn("Tema", width=140),
            "descricao": st.column_config.TextColumn("Promessa", width=400),
            "meta_quantitativa": st.column_config.TextColumn("Meta", width=160),
            "prazo": st.column_config.TextColumn("Prazo", width=120),
        },
    )

    # Detail expander
    with st.expander("Ver trechos originais dos planos"):
        for _, row in df_filt.iterrows():
            cor = _COR_CANDIDATO.get(row["candidato"], "#666")
            st.markdown(
                f"<div style='border-left:3px solid {cor};padding:8px 12px;margin-bottom:8px'>"
                f"<small><b>{row['candidato']}</b> · {row['tema']}</small><br>"
                f'<i>"{row["trecho_original"]}"</i>'
                f"</div>",
                unsafe_allow_html=True,
            )

    st.caption(
        "⚠️ Promessas extraídas por IA com revisão humana. "
        "Valide contra os PDFs originais antes de publicar qualquer número."
    )
