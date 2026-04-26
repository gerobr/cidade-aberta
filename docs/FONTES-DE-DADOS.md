# Fontes de Dados — Cidade Aberta

Última atualização: 2026-04-26

## Critérios de avaliação

- **Formato:** CSV, JSON, API REST, HTML (scrape), PDF, Shapefile/GeoJSON, Planilha
- **Frequência:** tempo-real, diário, semanal, mensal, anual, estático
- **Dificuldade de ingest (1–5):** 1 = download direto em formato aberto; 5 = PDF escaneado com OCR + parsing
- **Prioridade (1–3):** 1 = essencial pro MVP v0.1; 2 = v0.2; 3 = v0.3+

## Catálogo

### 1. Portal Transparência DF
- **URL:** https://www.transparencia.df.gov.br/ | https://www.dados.df.gov.br/
- **Dado relevante:** contratos, licitações, despesas por órgão (DER-DF, SEMOB, DFTrans)
- **Formato:** CSV, ODS
- **Frequência:** Mensal
- **Requer login?:** Não — download direto
- **Tem API?:** Sim — API CKAN ativa em `dados.df.gov.br/api/3/action/`. 237 datasets. Sem autenticação para leitura.
- **Dificuldade:** 2
- **Prioridade:** 1
- **Datasets relevantes:**
  - Licitações: CSV anual 2020–2025, atualização mensal. Cobre todos os órgãos do GDF.
  - Contratos/Convênios: CSV, atualização trimestral.
  - Despesas da Administração Pública: CSV via SIGGO.
  - Endpoint de descoberta: `https://www.dados.df.gov.br/api/3/action/package_show?id=portal-da-transparencia-licitacoes`
- **Notas:** O `transparencia.df.gov.br` é portal de consulta web com JavaScript pesado — não scrapetar diretamente. Usar `dados.df.gov.br` via API CKAN ou download direto de CSV anual. Filtrar por coluna de órgão para isolar DER-DF, SEMOB e DFTrans.

---

### 2. DFTrans / SEMOB
- **URL:** https://www.dftrans.df.gov.br/ | https://dfnoponto.semob.df.gov.br/ | https://www.dados.df.gov.br/
- **Dado relevante:** tarifas, linhas, frota; malha cicloviária georreferenciada
- **Formato:** CSV, ODS, KML, Shapefile (ZIP)
- **Frequência:** Irregular (datasets de linhas sem atualização regular; ciclovias com data de metadado de ago/2025 mas conteúdo de set/2018)
- **Requer login?:** Não
- **Tem API?:** Não — sem GTFS público, sem API de linhas/paradas/horários
- **Dificuldade:** 3
- **Prioridade:** 1
- **Datasets disponíveis no dados.df.gov.br (organização SEMOB):**
  1. **Malha Cicloviária Georreferenciada** — KML + Shapefile (ZIP) ← dataset prioritário
  2. Viagens com Bicicletas Compartilhadas do DF — ODS
  3. Informações Gerenciais do PTU/DF — ODS
  4. Dados dos Autos de Infração do STPC/DF — CSV, ODS
  5. Base de Autorizatários, Motoristas e Veículos de Táxi — ODS, CSV
- **Notas críticas:** Sem dados de linhas de ônibus, tarifas ou frota no portal aberto — maior lacuna do projeto. O DFTrans nunca publicou GTFS (confirmado pela comunidade de mobilidade). O "DF no Ponto" (`dfnoponto.semob.df.gov.br`) tem dados ricos mas sem API pública. O shapefile de ciclovias tem **conteúdo de 2018** apesar de metadado recente — é um achado importante para o projeto. O GeoMobi (`geomobi.semob.df.gov.br`) tem mapa de linhas/paradas com GeoServer subjacente, mas TLS inválido. Para dados de frota/linhas, alternativa pode ser LAI.

---

### 3. SIG-DF / Geoportal IDE-DF
- **URL:** https://www.ide.df.gov.br/geoportal (redireciona de `geoportal.seduh.df.gov.br`)
- **Dado relevante:** shapefiles de ciclovia e infraestrutura urbana, uso do solo, zoneamento
- **Formato:** KML, Shapefile, WMS/WFS (inferido — GeoServer no ecossistema confirmado)
- **Frequência:** Desconhecida
- **Requer login?:** Não para visualização; download de layers pode requerer navegação manual
- **Tem API?:** Provável WFS — evidência de GeoServer em `geoservicos.detran.df.gov.br` (mesmo ecossistema IDE-DF). Adota padrões OGC.
- **Dificuldade:** 3
- **Prioridade:** 1
- **Notas:** Portal JavaScript-heavy impediu análise completa. A IDE-DF é a Infraestrutura de Dados Espaciais do DF (SEDUH). Se WFS estiver funcional, ingest via `gpd.read_file(wfs_url)` é direto. Para MVP, o caminho mais imediato é o Shapefile de ciclovias da SEMOB no `dados.df.gov.br` (ver fonte 2). Para dados geoespaciais atualizados pós-2018, investigar camadas WFS da IDE-DF via `GetCapabilities`.
- **URL de investigação:** `https://ide.df.gov.br/geoserver/wfs?service=WFS&request=GetCapabilities` (a confirmar)

---

### 4. TCDF — Tribunal de Contas do Distrito Federal
- **URL:** https://www.tc.df.gov.br/ | https://www2.tc.df.gov.br/dados-abertos/
- **Dado relevante:** julgados de contas, relatórios de auditoria, fiscalização de contratos
- **Formato:** PDF (relatórios), Power BI (painel interativo)
- **Frequência:** Contínuo (relatórios publicados conforme decisões)
- **Requer login?:** Não para consultas públicas e relatórios
- **Tem API?:** Sim, mas limitada — `api-sorteio-relator.tc.df.gov.br` (apenas sorteio de processos). Painel de auditorias é Power BI sem API pública.
- **Dificuldade:** 4
- **Prioridade:** 2
- **Notas:** Alta relevância para fiscalização de contratos de DER-DF/SEMOB, mas extração automatizada custosa. PDFs de auditoria são texto pesquisável (não escaneados). Busca por processo, órgão ou assunto em `https://www.tc.df.gov.br/4-consultas/consultas`. Para MVP, usar dados.df.gov.br como fonte de contratos e reservar TCDF para aprofundamento investigativo manual. Alternativa estruturada: PNCP (`pncp.gov.br/api/consulta/` com Swagger documentado) pode cobrir contratos do GDF.

---

### 5. CLDF — Câmara Legislativa do Distrito Federal
- **URL:** https://www.cl.df.gov.br/ | https://dadosabertos.cl.df.gov.br/
- **Dado relevante:** projetos de lei, emendas orçamentárias, créditos adicionais
- **Formato:** JSON, CSV (portal de dados abertos); PDF, HTML (texto dos projetos)
- **Frequência:** Irregular
- **Requer login?:** Não
- **Tem API?:** Sim — portal `dadosabertos.cl.df.gov.br` com datasets em JSON/CSV (Aporema/CKAN-like)
- **Dificuldade:** 3
- **Prioridade:** 3
- **Datasets disponíveis:**
  - Emendas Orçamentárias — JSON/CSV
  - Projetos de Lei — JSON/CSV (metadados; texto integral em PDF/HTML)
  - Créditos Adicionais — JSON/CSV
  - Verbas Indenizatórias — JSON/CSV
- **Notas:** Portal de dados abertos mais jovem e menos rico que o federal. Para rastrear legislação sobre mobilidade: busca por "ciclovia", "tarifa", "transporte público" em `https://www.cl.df.gov.br/projetos`. Relevante para rastreio de promessas legislativas, mas não é prioridade no MVP de infraestrutura.

---

### 6. Diário Oficial DF (DODF)
- **URL:** https://dodf.df.gov.br/
- **Dado relevante:** publicações oficiais, extratos de contratos, editais, portarias de tarifas
- **Formato:** PDF (todas as edições)
- **Frequência:** Diário (edições ordinárias, especiais e suplementares; arquivo desde 1960)
- **Requer login?:** Não
- **Tem API?:** Não — apenas interface de busca web. Busca avançada com filtros: data, seção, tipo, órgão.
- **Dificuldade:** 4
- **Prioridade:** 2
- **Seções relevantes:**
  - Seção I: Atos Normativos (portarias de tarifas)
  - Seção III: Contratos, Editais, Extratos ← principal para fiscalização
- **Links úteis:**
  - PDF do dia: `https://www.dodf.df.gov.br/DiarioDia.pdf`
  - Busca avançada: `https://dodf.df.gov.br/` com filtros de data range, seção, órgão
- **Notas:** Alta relevância para confirmar publicação de contratos identificados no Portal da Transparência. PDFs de edições recentes são texto pesquisável (sem OCR necessário — `pdfplumber` suficiente). Estratégia: busca por órgão (DER-DF, SEMOB, DFTrans) + Seção III + range de datas. Verificar cobertura pelo projeto `querido-diario` (OKFN Brasil) — pode já ter scraper para DODF.

---

### 7. TSE — Planos de Governo 2022
- **URL:** https://divulgacandcontas.tse.jus.br/ | https://dadosabertos.tse.jus.br/dataset/candidatos-2022
- **Dado relevante:** planos de governo dos candidatos ao GDF 2022
- **Formato:** PDF (planos de governo), CSV (dados cadastrais de candidatos)
- **Frequência:** Estático (eleição 2022 encerrada)
- **Requer login?:** Não
- **Tem API?:** Sim — API REST não-oficial documentada em `github.com/augusto-herrmann/divulgacandcontas-doc` (OpenAPI 3.0.1, sem autenticação). Portal de Dados Abertos do TSE com CKAN em `dadosabertos.tse.jus.br`.
- **Dificuldade:** 3
- **Prioridade:** 1
- **Links diretos confirmados:**
  - **Ibaneis Rocha (MDB):** `https://divulgacandcontas.tse.jus.br/candidaturas/oficial/2022/BR/DF/546/candidatos/914117/5_1660251759170.pdf` — 72 páginas. Propõe 200 km de ciclovias (R$ 161,5 mi), expansão do metrô, VLT Aeroporto-Plano Piloto-Noroeste.
  - **Leandro Grass (PV):** 22 páginas. Propõe "revolução no transporte", "Bilhete Ir e Vir".
  - Dataset CSV completo: `https://cdn.tse.jus.br/estatistica/sead/odsele/consulta_cand/consulta_cand_2022.zip`
- **Estratégia de ingest:**
  1. Baixar `consulta_cand_2022.zip` (todos os candidatos 2022)
  2. Filtrar por `SG_UE = DF` e `DS_CARGO = GOVERNADOR`
  3. Extrair URL do plano de governo de cada candidato
  4. Baixar PDFs via URL direta
  5. Usar Claude API para extrair promessas de mobilidade em JSON estruturado
- **Notas:** PDFs são texto pesquisável (não escaneados). Este é o caso de uso mais natural da Claude API no projeto. Output (JSON com promessas categorizadas) deve ser revisado manualmente antes de versionar — "IA é inspeção, não fonte" (CLAUDE.md §3.5).

---

## Conclusões do Bloco 1

- Top 3 fontes pra atacar no Bloco 2 (ordem de trabalho):
  1. **Malha Cicloviária — SEMOB (dados.df.gov.br):** Dataset central do MVP. Shapefile + KML, download direto, sem autenticação. Ingest trivial via GeoPandas. Limitação documentável (dados de 2018 vs. realidade atual).
  2. **Licitações e Contratos — Portal Transparência DF (dados.df.gov.br):** API CKAN ativa, CSVs anuais 2020–2025, atualização mensal. Permite filtrar contratos de DER-DF/SEMOB/DFTrans. Dificuldade 2 — mais fácil de ingerir de todas as fontes de contrato.
  3. **Planos de Governo 2022 — TSE:** URLs diretas confirmadas para PDFs de Ibaneis e Leandro Grass. Estabelece o baseline de promessas para comparação. Primeiro uso da Claude API no projeto.
- **Principais riscos/obstáculos identificados:**
  - Sem GTFS público do DFTrans — dados de linhas/paradas/horários de ônibus não estão disponíveis como dados abertos. Maior lacuna para o módulo de transporte público.
  - Shapefile de ciclovias da SEMOB tem conteúdo de 2018 (metadado desatualizado é enganoso) — para dados atuais, precisará de IDE-DF/WFS ou LAI.
  - Portal IDE-DF com JavaScript pesado dificultou análise — WFS não confirmado diretamente.
  - TCDF e DODF têm dados de alto valor mas ingest custoso (PDFs, sem API estruturada).
- **Próxima decisão a tomar:** Estratégia para dados de linhas de ônibus — scraping do "DF no Ponto", contato com SEMOB via LAI, ou foco inicial apenas em ciclovias e postergar módulo de ônibus para Bloco 3+.
