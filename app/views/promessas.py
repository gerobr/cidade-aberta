"""Promessas de mobilidade — Ibaneis Rocha 2022, com revisão manual de execução.

Read-only editorial dashboard. Original tab from the v0.1 observatory,
preserved during the pivot to community reporting.
"""

from __future__ import annotations

import json

import pandas as pd
import streamlit as st

import cidade_aberta.ingest.osm_ciclovias as osm_mod
import cidade_aberta.ingest.semob_ciclovias as semob_mod
import cidade_aberta.ingest.transparencia_licitacoes as lic_mod
from cidade_aberta.paths import DATA_PROCESSED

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

_STATUS_LABEL = {
    "encontrado": "✅ Encontrado",
    "parcial": "⚠️ Parcial",
    "nao_encontrado": "❌ Não encontrado",
    "nao_aplicavel": "—",
}

_FOCAL_CANDIDATO = "Ibaneis Rocha"
_PDF_URL = {_FOCAL_CANDIDATO: "/app/static/ibaneis_plano_gov_2022.pdf"}


@st.cache_data
def _load_promessas() -> dict:  # type: ignore[return]
    path = DATA_PROCESSED / "tse" / "promessas_mobilidade.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text())


@st.cache_data
def _load_promessas_meta() -> dict:  # type: ignore[return]
    path = DATA_PROCESSED / "tse" / "promessas_mobilidade.meta.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text())


@st.cache_data
def _load_promessas_status() -> dict:  # type: ignore[return]
    path = DATA_PROCESSED / "tse" / "promessas_status.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text())


@st.cache_data(show_spinner="Carregando licitações de mobilidade...")
def _load_licitacoes() -> pd.DataFrame:  # type: ignore[return]
    parquet = DATA_PROCESSED / "transparencia" / "licitacoes_mobilidade.parquet"
    if parquet.exists():
        return pd.read_parquet(parquet)
    return lic_mod.fetch_and_parse()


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
    st.subheader(f"Promessas de Mobilidade — {_FOCAL_CANDIDATO} (Plano de Governo 2022)")

    promessas_full = _load_promessas()
    if not promessas_full:
        st.warning("Arquivo de promessas não encontrado em data/processed/tse/.")
        st.stop()

    promessas = {k: v for k, v in promessas_full.items() if k == _FOCAL_CANDIDATO}

    meta = _load_promessas_meta()
    fontes_pdf = meta.get("fontes_pdf", {})
    fonte_zip = meta.get("fonte_zip", "")
    data_extracao = meta.get("data_extracao", "—")
    modelo = meta.get("modelo", "")
    pdf_focal = fontes_pdf.get(_FOCAL_CANDIDATO, "—")
    pdf_url_focal = _PDF_URL.get(_FOCAL_CANDIDATO, "")
    st.caption(
        f"**Origem dos dados:** Tribunal Superior Eleitoral — Planos de governo "
        f"registrados na eleição de **2022** · "
        f"PDF original: [{pdf_focal}]({pdf_url_focal}) · "
        f"ZIP completo da TSE: [{fonte_zip}]({fonte_zip}) · "
        f"Extração estruturada por IA ({modelo}) em **{data_extracao}**, "
        f"com revisão humana."
    )

    # ── SÍNTESE EDITORIAL — RETROSPECTIVO IBANEIS 2022–2026 ──────────────────
    bike_temas = {"ciclovia", "bicicletário", "bicicleta compartilhada", "mobilidade ativa"}
    n_ibaneis = len(promessas.get("Ibaneis Rocha", []))
    bike_ibaneis = sum(1 for p in promessas.get("Ibaneis Rocha", []) if p["tema"] in bike_temas)

    df_lic_synth = _load_licitacoes()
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
    km_semob_b = _load_semob()["km"].sum()
    gdf_osm_b = _load_osm()
    osm_txt = f"OSM atual = {gdf_osm_b['km'].sum():.0f} km · " if gdf_osm_b is not None else ""
    st.info(
        f"**Baseline cicloviário:** SEMOB set/2018 = {km_semob_b:.0f} km · "
        f"{osm_txt}"
        "Ibaneis cita 200 km como rede existente no plano de 2022."
    )

    status_data = _load_promessas_status()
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

    rows = []
    for candidato, lista in promessas.items():
        for p in lista:
            st_info = _lookup_status(candidato, p["descricao"])
            rows.append(
                {
                    "tema": _TEMA_LABEL.get(p["tema"], p["tema"]),
                    "descricao": p["descricao"],
                    "meta_quantitativa": p.get("meta_quantitativa") or "—",
                    "prazo": p.get("prazo") or "—",
                    "status": _STATUS_LABEL.get(st_info["status"], "—"),
                    "fonte": "TSE 2022",
                    "fonte_pdf_label": fontes_pdf.get(candidato, "—"),
                    "fonte_pdf_url": _PDF_URL.get(candidato, ""),
                    "data_extracao": data_extracao,
                    "nota_revisao": st_info.get("nota", ""),
                    "trecho_original": p.get("trecho_original", ""),
                    "_candidato": candidato,
                }
            )
    df = pd.DataFrame(rows)

    temas = sorted(df["tema"].unique())
    temas_sel = st.multiselect("Filtrar por tema", temas, default=temas)
    df_filt = df[df["tema"].isin(temas_sel)]

    cor_focal = _COR_CANDIDATO.get(_FOCAL_CANDIDATO, "#666")
    st.markdown(
        f"<div style='padding:12px;border-left:4px solid {cor_focal};"
        f"background:#f8f9fa;color:#222;margin-bottom:12px'>"
        f"<b style='color:{cor_focal}'>{_FOCAL_CANDIDATO}</b> · "
        f"{len(df_filt)} promessa(s) com os filtros aplicados (de {len(df)} totais)"
        f"</div>",
        unsafe_allow_html=True,
    )

    st.divider()

    st.dataframe(
        df_filt[
            [
                "tema",
                "descricao",
                "meta_quantitativa",
                "prazo",
                "status",
                "fonte",
                "fonte_pdf_url",
                "data_extracao",
            ]
        ],
        use_container_width=True,
        hide_index=True,
        column_config={
            "tema": st.column_config.TextColumn("Tema", width=130),
            "descricao": st.column_config.TextColumn("Promessa", width=380),
            "meta_quantitativa": st.column_config.TextColumn("Meta", width=130),
            "prazo": st.column_config.TextColumn("Prazo", width=90),
            "status": st.column_config.TextColumn(
                "Execução (revisão manual)",
                width=170,
                help=("Veredicto de revisão humana cruzando promessa com licitações DER/SEMOB."),
            ),
            "fonte": st.column_config.TextColumn(
                "Origem",
                width=100,
                help="Fonte primária da promessa: plano de governo registrado no TSE.",
            ),
            "fonte_pdf_url": st.column_config.LinkColumn(
                "PDF original",
                width=140,
                display_text="Abrir PDF",
                help="Abre o plano de governo original do TSE numa nova aba.",
            ),
            "data_extracao": st.column_config.TextColumn(
                "Extraído em",
                width=120,
                help="Data em que a promessa foi extraída do PDF para esta base.",
            ),
        },
    )

    notas_revisao = df_filt[df_filt["nota_revisao"].astype(bool)]
    if not notas_revisao.empty:
        with st.expander("Notas da revisão manual de execução"):
            for _, row in notas_revisao.iterrows():
                st.markdown(
                    f"<div style='border-left:3px solid {cor_focal};padding:8px 12px;"
                    f"margin-bottom:8px;background:#fafafa;color:#222'>"
                    f"<small><b>{row['tema']}</b> · "
                    f"<b>{row['status']}</b></small><br>"
                    f"<i>Promessa:</i> {row['descricao']}<br>"
                    f"<i>Nota:</i> {row['nota_revisao']}"
                    f"</div>",
                    unsafe_allow_html=True,
                )

    with st.expander("Ver trechos originais do plano"):
        for _, row in df_filt.iterrows():
            st.markdown(
                f"<div style='border-left:3px solid {cor_focal};"
                f"padding:8px 12px;margin-bottom:8px'>"
                f"<small><b>{row['tema']}</b> · "
                f"Fonte: TSE 2022 · {row['fonte_pdf_label']}</small><br>"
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

    df_lic = _load_licitacoes()

    if df_lic.empty:
        st.warning("Dados de licitações não disponíveis.")
        return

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
            "Nenhuma licitação com palavras-chave cicloviárias encontrada nos dados disponíveis."
        )
    else:
        por_ano = (
            df_cic.groupby("ano")["total_homologado"]
            .sum()
            .reset_index()
            .rename(columns={"ano": "Ano", "total_homologado": "Valor (R$)"})
        )
        st.bar_chart(por_ano.set_index("Ano"), y="Valor (R$)")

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
            df_mob["total_homologado"] = df_mob["total_homologado"].apply(lambda v: f"R$ {v:,.0f}")
            st.dataframe(df_mob, use_container_width=True, hide_index=True)

    st.caption(
        "⚠️ Limitação: o filtro por palavra-chave captura apenas contratos que mencionam "
        "'ciclovia' explicitamente no objeto. Contratos de mobilidade ativa integrados a obras "
        "maiores podem não aparecer aqui."
    )


# Streamlit page entrypoint
render()
