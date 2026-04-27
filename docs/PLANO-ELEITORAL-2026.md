# Plano — Cidade Aberta: Eleição Distrital 2026

Eleição para Governador do DF: **4 de outubro de 2026** (1º turno) · **25 de outubro** (2º turno).

O projeto tem uma janela de alta relevância pública: de agora até outubro, o dashboard
"prometeu vs. fez" é exatamente o que jornalistas, assessorias parlamentares e ONGs precisam.
Este arquivo é o backlog priorizado. Cada item tem um checkbox — marcar quando concluído.

---

## Fase 1 — Retrospectivo Ibaneis (maio 2026) · _meta: v0.1 público_

Objetivo: publicar o dashboard com a síntese editorial do mandato 2022–2026 antes que a campanha
comece a distorcer o histórico.

### 1.1 Fechar narrativa no dashboard
- [ ] Adicionar bloco de síntese no topo da aba "Promessas vs. Realidade":
  - Total de promessas de mobilidade extraídas (Ibaneis vs. Grass)
  - Licitações cicloviárias encontradas: 3 contratos, R$ 20,2M
  - Conclusão editorial: das promessas de ciclovia, nenhum contrato dedicado — apenas
    ciclovias como componente de obras viárias (DF-205, DF-473)
- [ ] Adicionar nota sobre o que *não* foi encontrado (ausência também é dado)
- [ ] Revisar manualmente as 3 promessas de ciclovia do Ibaneis contra os contratos —
  validar se algum contrato corresponde a alguma promessa específica

### 1.2 Dados de execução orçamentária (além de licitações)
- [ ] Explorar endpoint de **despesas/empenhos** do Portal Transparência DF
  - URL provável: `dados.df.gov.br` · dataset "Despesas da Administração Pública"
  - Filtrar por UG: DER-DF (926120) e SEMOB (código a confirmar)
  - Cruzar com os números das licitações já capturadas para verificar execução real
- [ ] Criar módulo `src/cidade_aberta/ingest/transparencia_despesas.py`
  - Seguir mesma convenção: `fetch() → Path`, `parse(path) → pd.DataFrame`
- [ ] Adicionar coluna "valor empenhado" ao lado de "valor homologado" na tabela do dashboard

### 1.3 Qualidade de código e testes
- [ ] Escrever testes em `tests/test_transparencia_licitacoes.py`:
  - `_parse_brl`: valores normais, vazio, NaN, valor sem centavos ("1.000")
  - Filtro de órgão: garante que DER e SEMOB passam; Saúde não passa
  - Filtro ciclovia: "CICLOVIA" passa; "CICLOFOSFAMIDA" não passa
- [ ] Escrever testes em `tests/test_tse_planos_gov.py` (parsing de promessas)
- [ ] Registrar ADR-003 em `docs/DECISOES.md` (decisões do trabalho de licitações)

### 1.4 Deploy v0.1
- [ ] Verificar se `data/processed/` commitado é suficiente para o deploy (não baixar raw na startup)
- [ ] Criar `app/requirements.txt` ou confirmar que `pyproject.toml` basta para Streamlit Cloud
- [ ] Publicar em Streamlit Community Cloud (gratuito)
- [ ] Adicionar URL pública ao README

---

## Fase 2 — Interface (maio/junho 2026)

Objetivo: o dashboard precisa comunicar pro público não-técnico, não só pra quem já sabe o que
procura. Hoje é funcional; precisa ser legível.

### 2.1 Aba "Promessas vs. Realidade"
- [ ] Card de resumo no topo com **veredicto editorial** (ex.: "3 de 12 promessas com execução
  identificada") — destaque visual, não texto corrido
- [ ] Linha do tempo visual: promessa (2022) → licitação (ano) → situação atual
- [ ] Indicador de status por promessa: `✅ encontrado` / `⚠️ parcial` / `❌ não encontrado`
- [ ] Filtro "Apenas ciclovias" ativo por padrão (tema mais relevante pro MVP)

### 2.2 Aba "Malha Cicloviária"
- [ ] Tooltip mais rico no mapa: ao clicar num trecho, mostrar dados de qualidade (nota_final,
  pavimento, iluminação) quando disponível (SEMOB)
- [ ] Adicionar camada de bairros/RAs no mapa para contexto geográfico
- [ ] Botão "Exportar KM por RA" (CSV download) — útil pra jornalistas
- [ ] Legenda de cores sempre visível (hoje some quando não há dados filtrados)

### 2.3 Geral
- [ ] Cabeçalho com contexto editorial: "O que é este projeto e como usar"
- [ ] Seção "Metodologia" linkando pros scripts e fontes
- [ ] Responsivo para mobile (testar no celular)
- [ ] Favicon e meta tags para compartilhamento social (og:title, og:description)
- [ ] Cor e tipografia: hoje é o default Streamlit — considerar paleta consistente

---

## Fase 3 — Execução orçamentária completa (junho 2026) · _meta: v0.2_

Objetivo: fechar o ciclo promessa → contrato → pagamento. Hoje só temos licitações (intenção
de contratar). Empenho = reserva orçamentária; liquidação = obra aceita; pagamento = dinheiro saiu.

- [ ] Ingerir dataset de despesas do Portal Transparência DF por órgão e programa
- [ ] Mapear código de programa orçamentário de ciclovias/mobilidade ativa (verificar LOA 2024/2025)
- [ ] Cruzar licitações (número) com empenhos para validar execução
- [ ] Adicionar painel "Orçamento" no dashboard: dotação inicial vs. empenhado vs. liquidado vs. pago
- [ ] Investigar execução do **Plano Diretor de Ciclovias** (se houver) via CLDF ou SEMOB

---

## Fase 4 — Planos de Governo 2026 (julho/agosto 2026) · _meta: v0.3_

**Gatilho:** TSE publica os planos quando os candidatos registram candidatura (~agosto 2026).
URL base provável: `cdn.tse.jus.br/estatistica/sead/odsele/proposta_governo/proposta_governo_2026_DF.zip`

- [ ] Monitorar periodicamente a partir de julho:
  ```
  curl -I https://cdn.tse.jus.br/estatistica/sead/odsele/proposta_governo/proposta_governo_2026_DF.zip
  ```
- [ ] Quando disponível: rodar `tse_planos_gov.py` com o novo ZIP (só mudar URL e ano)
- [ ] Extrair promessas de mobilidade dos candidatos 2026 com Claude API
- [ ] Atualizar dashboard com aba ou filtro "Eleição 2026"
- [ ] Comparação lado a lado: o que foi prometido em 2022 vs. o que está sendo prometido em 2026
  (repetição de promessa não cumprida é dado jornalístico relevante)
- [ ] Identificar candidatos prioritários (governador + vice; os demais são ruído no DF)

---

## Fase 5 — Monitoramento automático (agosto–outubro 2026) · _meta: v0.4_

Objetivo: detectar movimentações eleitoreiras — obras aceleradas ou licitações suspeitas
perto da eleição.

- [ ] Script `scripts/monitor_licitacoes.py` que:
  - Baixa a versão mais recente do CSV do ano corrente
  - Compara com snapshot anterior
  - Imprime novas licitações de DER/SEMOB
- [ ] Agendar via `cron` ou GitHub Actions (weekly): rodar o monitor e abrir issue se houver novo
- [ ] Alerta específico: licitações de ciclovia/mobilidade ativa > R$ 1M abertas entre ago–out 2026
- [ ] Dashboard: adicionar data da última atualização dos dados e botão "Atualizar" (força re-fetch)

---

## Backlog / Ideias não priorizadas

- Expandir para contratos (não só licitações) — dataset separado no Portal Transparência
- Cruzamento com DODF: publicações de adjudicação e homologação como segunda fonte
- LAI automatizada para dados que não têm API (linhas de ônibus, GTFS DFTrans)
- API pública do Cidade Aberta para parceiros (jornalismo, mandatos)
- Expansão para segunda cidade (Goiânia? São Paulo? — decidir com base em parceria)
- Newsletter automatizada com achados mensais

---

_Última atualização: 2026-04-27_
