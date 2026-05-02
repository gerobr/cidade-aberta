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


@st.cache_data
def load_promessas_meta() -> dict:  # type: ignore[return]
    path = DATA_PROCESSED / "tse" / "promessas_mobilidade.meta.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text())


@st.cache_data
def load_promessas_status() -> dict:  # type: ignore[return]
    path = DATA_PROCESSED / "tse" / "promessas_status.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text())


_STATUS_LABEL = {
    "encontrado": "✅ Encontrado",
    "parcial": "⚠️ Parcial",
    "nao_encontrado": "❌ Não encontrado",
    "nao_aplicavel": "—",
}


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

    promessas = load_promessas()
    if not promessas:
        st.warning("Arquivo de promessas não encontrado em data/processed/tse/.")
        st.stop()

    # Provenance block — required by CLAUDE.md (rastreabilidade de dado)
    meta = load_promessas_meta()
    fontes_pdf = meta.get("fontes_pdf", {})
    fonte_zip = meta.get("fonte_zip", "")
    data_extracao = meta.get("data_extracao", "—")
    modelo = meta.get("modelo", "")
    pdfs_lista = "; ".join(f"{c}: {p}" for c, p in fontes_pdf.items())
    st.caption(
        f"**Origem dos dados:** Tribunal Superior Eleitoral — Planos de governo "
        f"registrados na eleição de **2022** · arquivo ZIP: "
        f"[{fonte_zip}]({fonte_zip}) · PDFs originais: {pdfs_lista} · "
        f"Extração estruturada por IA ({modelo}) em **{data_extracao}**, "
        f"com revisão humana."
    )

    # ── SÍNTESE EDITORIAL — RETROSPECTIVO IBANEIS 2022–2026 ──────────────────
    _BIKE_TEMAS = {"ciclovia", "bicicletário", "bicicleta compartilhada", "mobilidade ativa"}
    n_ibaneis = len(promessas.get("Ibaneis Rocha", []))
    bike_ibaneis = sum(1 for p in promessas.get("Ibaneis Rocha", []) if p["tema"] in _BIKE_TEMAS)

    df_lic_synth = load_licitacoes()
    if not df_lic_synth.empty:
        df_cic_synth = df_lic_synth[df_lic_synth["relacionado_ciclovia"]]
        n_contratos = len(df_cic_synth)
        valor_contratos_mi = df_cic_synth["total_homologado"].sum() / 1e6
    else:
        n_contratos = 0
        valor_contratos_mi = 0.0

    st.markdown(
        f"""
<div style='background:#fff8e1;border-left:5px solid #f39c12;padding:16px 20px;
border-radius:4px;margin-bottom:16px;color:#222'>
<h4 style='margin:0 0 12px 0;color:#7d5a00'>Retrospectivo Ibaneis 2022–2026 — síntese editorial</h4>
<ul style='margin:0;padding-left:20px;line-height:1.7;color:#222'>
<li><b>{n_ibaneis} promessas de mobilidade</b> extraídas do plano de governo de
Ibaneis Rocha (2022), das quais <b>{bike_ibaneis} de mobilidade ativa</b>
(ciclovia, bicicletário, bicicleta compartilhada).</li>
<li><b>{n_contratos} licitações cicloviárias homologadas</b> por DER-DF e SEMOB
em 2022–2025, totalizando <b>R$ {valor_contratos_mi:.1f} M</b>.</li>
<li><b>Conclusão:</b> das promessas específicas de ciclovia de Ibaneis
(EPIA Balão do Torto–Catetinho, Lago Sul, Lago Norte),
<b>nenhum contrato dedicado</b> foi identificado. Os 3 contratos com palavra-chave
cicloviária são: pavimentação da DF-205 (ciclovia como item de obra rodoviária),
projeto da DF-473 (rodovia + ciclovia em região distinta da prometida),
e instalação de paraciclos pela SEMOB em 2025 (estacionamento, não infraestrutura cicloviária).</li>
</ul>
<p style='margin:12px 0 0 0;font-size:13px;color:#555'>
<b>Ausência também é dado:</b> não foram encontrados contratos dedicados de implantação
ou ampliação de rede cicloviária no recorte DER-DF/SEMOB. O filtro pode subestimar
contratos de pavimentação urbana com ciclovia embutida — investigação manual
recomendada antes de publicação.
</p>
</div>
        """,
        unsafe_allow_html=True,
    )

    # KM baselines
    km_semob_b = load_semob()["km"].sum()
    gdf_osm_b = load_osm()
    osm_txt = f"OSM atual = {gdf_osm_b['km'].sum():.0f} km · " if gdf_osm_b is not None else ""
    st.info(
        f"**Baseline cicloviário:** SEMOB set/2018 = {km_semob_b:.0f} km · "
        f"{osm_txt}"
        "Ibaneis cita 200 km como rede existente no plano de 2022."
    )

    # Manual review status — keyed by (candidato, prefix of descricao)
    status_data = load_promessas_status()
    status_index: dict[tuple[str, str], dict] = {}
    for cand, items in status_data.items():
        if cand.startswith("_"):
            continue
        for it in items:
            key = (cand, it["descricao_match"][:60])
            status_index[key] = it

    def _lookup_status(cand: str, descricao: str) -> dict:
        for (c, prefix), it in status_index.items():
            if c == cand and (prefix == "*" or descricao.startswith(prefix)):
                return it
        return {"status": "nao_aplicavel", "nota": ""}

    # Flatten promises into a DataFrame
    rows = []
    for candidato, lista in promessas.items():
        for p in lista:
            st_info = _lookup_status(candidato, p["descricao"])
            rows.append(
                {
                    "candidato": candidato,
                    "tema": _TEMA_LABEL.get(p["tema"], p["tema"]),
                    "descricao": p["descricao"],
                    "meta_quantitativa": p.get("meta_quantitativa") or "—",
                    "prazo": p.get("prazo") or "—",
                    "status": _STATUS_LABEL.get(st_info["status"], "—"),
                    "fonte": "TSE 2022",
                    "fonte_pdf": fontes_pdf.get(candidato, "—"),
                    "data_extracao": data_extracao,
                    "nota_revisao": st_info.get("nota", ""),
                    "trecho_original": p.get("trecho_original", ""),
                }
            )
    df = pd.DataFrame(rows)

    # Filters
    col_f1, col_f2 = st.columns(2)
    candidatos = sorted(df["candidato"].unique())
    # Default to Ibaneis only — this tab is the retrospective of the current
    # mandate, not an electoral comparison. Grass is opt-in for context.
    default_cand = [c for c in candidatos if c == "Ibaneis Rocha"] or candidatos
    cand_sel = col_f1.multiselect(
        "Candidato",
        candidatos,
        default=default_cand,
        help=(
            "Por padrão, apenas Ibaneis Rocha (mandato 2022-2026, foco do retrospectivo). "
            "Adicione Leandro Grass para comparação histórica do que foi prometido pela "
            "oposição em 2022."
        ),
    )
    temas = sorted(df["tema"].unique())
    temas_sel = col_f2.multiselect("Tema", temas, default=temas)

    df_filt = df[df["candidato"].isin(cand_sel) & df["tema"].isin(temas_sel)]

    # Count per candidate
    col1, col2 = st.columns(2)
    for col, cand in zip([col1, col2], candidatos, strict=False):
        n = len(df_filt[df_filt["candidato"] == cand])
        cor = _COR_CANDIDATO.get(cand, "#666")
        col.markdown(
            f"<div style='padding:12px;border-left:4px solid {cor};"
            f"background:#f8f9fa;color:#222'>"
            f"<b style='color:{cor}'>{cand}</b><br>{n} promessa(s) filtrada(s)"
            f"</div>",
            unsafe_allow_html=True,
        )

    st.divider()

    # Table
    st.dataframe(
        df_filt[
            [
                "candidato",
                "tema",
                "descricao",
                "meta_quantitativa",
                "prazo",
                "status",
                "fonte",
                "fonte_pdf",
                "data_extracao",
            ]
        ],
        use_container_width=True,
        hide_index=True,
        column_config={
            "candidato": st.column_config.TextColumn("Candidato", width=140),
            "tema": st.column_config.TextColumn("Tema", width=130),
            "descricao": st.column_config.TextColumn("Promessa", width=360),
            "meta_quantitativa": st.column_config.TextColumn("Meta", width=130),
            "prazo": st.column_config.TextColumn("Prazo", width=90),
            "status": st.column_config.TextColumn(
                "Execução (revisão manual)",
                width=170,
                help=(
                    "Veredicto de revisão humana cruzando promessa com licitações DER/SEMOB. "
                    "Apenas promessas do mandato vigente (Ibaneis 2022-2026) recebem status."
                ),
            ),
            "fonte": st.column_config.TextColumn(
                "Origem",
                width=100,
                help="Fonte primária da promessa: plano de governo registrado no TSE.",
            ),
            "fonte_pdf": st.column_config.TextColumn(
                "PDF original",
                width=200,
                help="Nome do arquivo PDF dentro do ZIP da TSE 2022.",
            ),
            "data_extracao": st.column_config.TextColumn(
                "Extraído em",
                width=120,
                help="Data em que a promessa foi extraída do PDF para esta base.",
            ),
        },
    )

    # Manual review notes for non-empty cases
    notas_revisao = df_filt[df_filt["nota_revisao"].astype(bool)]
    if not notas_revisao.empty:
        with st.expander("Notas da revisão manual de execução"):
            for _, row in notas_revisao.iterrows():
                cor = _COR_CANDIDATO.get(row["candidato"], "#666")
                st.markdown(
                    f"<div style='border-left:3px solid {cor};padding:8px 12px;"
                    f"margin-bottom:8px;background:#fafafa;color:#222'>"
                    f"<small><b>{row['candidato']}</b> · {row['tema']} · "
                    f"<b>{row['status']}</b></small><br>"
                    f"<i>Promessa:</i> {row['descricao']}<br>"
                    f"<i>Nota:</i> {row['nota_revisao']}"
                    f"</div>",
                    unsafe_allow_html=True,
                )

    # Detail expander
    with st.expander("Ver trechos originais dos planos"):
        for _, row in df_filt.iterrows():
            cor = _COR_CANDIDATO.get(row["candidato"], "#666")
            st.markdown(
                f"<div style='border-left:3px solid {cor};padding:8px 12px;margin-bottom:8px'>"
                f"<small><b>{row['candidato']}</b> · {row['tema']} · "
                f"Fonte: TSE 2022 · {row['fonte_pdf']}</small><br>"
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
