"""Streamlit app for Cidade Aberta dashboard."""

import json

import folium
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

import cidade_aberta.ingest.osm_ciclovias as osm_mod
import cidade_aberta.ingest.semob_ciclovias as semob_mod
import cidade_aberta.ingest.transparencia_licitacoes as lic_mod
from cidade_aberta.paths import DATA_PROCESSED

st.set_page_config(
    page_title="Cidade Aberta",
    page_icon="🚲",
    layout="wide",
)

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


@st.cache_data(show_spinner="Carregando SEMOB 2018...")
def load_semob():  # type: ignore[return]
    return semob_mod.parse(semob_mod.fetch())


@st.cache_data(show_spinner="Carregando OSM (dados atuais)...")
def load_osm():  # type: ignore[return]
    try:
        return osm_mod.parse(osm_mod.fetch())
    except Exception:
        return None


@st.cache_data
def load_promessas() -> dict:  # type: ignore[return]
    path = DATA_PROCESSED / "tse" / "promessas_mobilidade.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text())


@st.cache_data(show_spinner="Carregando licitações de mobilidade...")
def load_licitacoes() -> pd.DataFrame:  # type: ignore[return]
    parquet = DATA_PROCESSED / "transparencia" / "licitacoes_mobilidade.parquet"
    if parquet.exists():
        return pd.read_parquet(parquet)
    return lic_mod.fetch_and_parse()


st.title("Cidade Aberta")
st.caption("Observatório de mobilidade urbana do Distrito Federal")

tab_mapa, tab_promessas = st.tabs(["🗺️ Malha Cicloviária", "📋 Promessas vs. Realidade"])

# ──────────────────────────────────────────────
# TAB 1 — MAPA
# ──────────────────────────────────────────────
with tab_mapa:
    st.subheader("Malha Cicloviária do DF")

    fonte_sel = st.radio(
        "Fonte de dados",
        ["SEMOB/DF — set/2018 (oficial)", "OpenStreetMap — atual (colaborativo)"],
        horizontal=True,
    )
    use_osm = fonte_sel.startswith("OpenStreetMap")

    if use_osm:
        gdf_osm = load_osm()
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
        gdf = load_semob()
        tipologia_map = _SEMOB_TIPOLOGIA
        name_col = "nome_trecho"
        has_ra = True

    # Comparison banner
    km_semob = load_semob()["km"].sum()
    gdf_osm_banner = load_osm()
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
        st.warning("Arquivo de promessas não encontrado em data/processed/tse/.")
        st.stop()

    # KM baselines
    km_semob_b = load_semob()["km"].sum()
    gdf_osm_b = load_osm()
    osm_txt = f"OSM atual = {gdf_osm_b['km'].sum():.0f} km · " if gdf_osm_b is not None else ""
    st.info(
        f"**Baseline cicloviário:** SEMOB set/2018 = {km_semob_b:.0f} km · "
        f"{osm_txt}"
        "Ibaneis cita 200 km como rede existente no plano de 2022."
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

    # ── LICITAÇÕES DE EXECUÇÃO ──────────────────────────────────────────────
    st.divider()
    st.subheader("Execução — Licitações Cicloviárias (DER-DF + SEMOB, 2022–2025)")
    st.caption(
        "Fonte: Portal da Transparência DF · dados.df.gov.br · "
        "Filtro: órgãos DER-DF e SEMOB · "
        "Objeto contém 'ciclovi', 'ciclofaix', 'ciclorrota' ou 'mobilidade ativa'"
    )

    df_lic = load_licitacoes()

    if df_lic.empty:
        st.warning("Dados de licitações não disponíveis.")
    else:
        df_cic = df_lic[df_lic["relacionado_ciclovia"]].copy()

        col_k1, col_k2, col_k3 = st.columns(3)
        col_k1.metric("Licitações cicloviárias encontradas", len(df_cic))
        col_k2.metric(
            "Valor total homologado",
            f"R$ {df_cic['total_homologado'].sum() / 1e6:.1f} M",
        )
        col_k3.metric(
            "Licitações mobilidade (todos os temas)",
            len(df_lic),
            help="Total de licitações de DER-DF + SEMOB no período",
        )

        if df_cic.empty:
            st.info(
                "Nenhuma licitação com palavras-chave cicloviárias"
                " encontrada nos dados disponíveis."
            )
        else:
            # Year breakdown bar
            por_ano = (
                df_cic.groupby("ano")["total_homologado"]
                .sum()
                .reset_index()
                .rename(columns={"ano": "Ano", "total_homologado": "Valor (R$)"})
            )
            st.bar_chart(por_ano.set_index("Ano"), y="Valor (R$)")

            # Contract table
            df_display = df_cic[
                [
                    "ano",
                    "numero_licitacao",
                    "modalidade",
                    "situacao",
                    "orgao",
                    "total_homologado",
                    "objeto",
                ]
            ].copy()
            df_display["total_homologado"] = df_display["total_homologado"].apply(
                lambda v: f"R$ {v:,.0f}"
            )
            df_display["objeto"] = df_display["objeto"].str[:200]
            st.dataframe(
                df_display,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "ano": st.column_config.NumberColumn("Ano", width=60),
                    "numero_licitacao": st.column_config.TextColumn("Nº Licitação", width=110),
                    "modalidade": st.column_config.TextColumn("Modalidade", width=120),
                    "situacao": st.column_config.TextColumn("Situação", width=160),
                    "orgao": st.column_config.TextColumn("Órgão", width=180),
                    "total_homologado": st.column_config.TextColumn("Valor", width=120),
                    "objeto": st.column_config.TextColumn("Objeto (resumido)", width=400),
                },
            )

            with st.expander("Ver licitações de mobilidade (todos os temas)"):
                df_mob = df_lic[
                    [
                        "ano",
                        "numero_licitacao",
                        "modalidade",
                        "situacao",
                        "orgao",
                        "total_homologado",
                    ]
                ].copy()
                df_mob["total_homologado"] = df_mob["total_homologado"].apply(
                    lambda v: f"R$ {v:,.0f}"
                )
                st.dataframe(df_mob, use_container_width=True, hide_index=True)

        st.caption(
            "⚠️ Limitação: o filtro por palavra-chave captura apenas contratos que mencionam "
            "'ciclovia' explicitamente no objeto. Contratos de mobilidade ativa integrados a obras "
            "maiores podem não aparecer aqui."
        )
