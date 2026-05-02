# Decisões de Arquitetura — Cidade Aberta

Este arquivo registra decisões importantes do projeto no formato ADR leve (Architecture Decision Record).

## ADR-001: Setup inicial do projeto (2026-04-23)

### Contexto
Iniciando o projeto Cidade Aberta do zero. Precisávamos estabelecer a estrutura base, ferramentas de desenvolvimento e convenções antes de começar a trabalhar com dados.

### Decisão
- Escolhemos `uv` como gerenciador de dependências (mais rápido que pip/poetry, nativo ao Python 3.12+)
- `ruff` para linting e formatação (substitui black, isort, flake8 com performance superior)
- `mypy` em modo strict para tipagem estática (exceto notebooks)
- `pytest` para testes
- `pre-commit` para garantir qualidade antes de commits
- Estrutura de pastas separando claramente: ingest, transform, analysis, ai, viz

### Alternativas consideradas
- **Poetry vs uv:** Poetry é mais maduro, mas uv é significativamente mais rápido e já é padrão em projetos novos
- **Black+isort+flake8 vs ruff:** Ruff unifica tudo e é 10-100x mais rápido
- **Estrutura flat vs modular:** Optamos por modular desde o início para evitar refatoração quando o projeto crescer, mas mantendo módulos simples (sem classes base prematuras)

### Consequências
- ✅ Setup rápido de desenvolvimento para novos contribuidores (`uv sync` e pronto)
- ✅ Qualidade de código garantida via pre-commit hooks
- ✅ Tipagem estrita previne bugs antes de rodar
- ⚠️ Curva de aprendizado mínima com `uv` (mas documentação é boa)
- ⚠️ Estrutura de módulos pode parecer "vazia" no início, mas evita big refactor depois

### Próximos passos
Explorar as 7 fontes de dados e preencher `FONTES-DE-DADOS.md` para definir prioridades do Bloco 2.

---

## ADR-002: Ordem de ataque às fontes de dados — Bloco 2 (2026-04-26)

### Contexto
Após exploração das 7 fontes previstas no Bloco 1, precisávamos definir quais atacar primeiro no Bloco 2. Critérios: relevância pro MVP (ciclovias + fiscalização), facilidade de acesso, e qualidade dos dados disponíveis.

### Decisão
Top 3 para o Bloco 2:
1. **Malha Cicloviária — SEMOB (dados.df.gov.br):** Shapefile + KML, download direto, ingest via GeoPandas. Dados de 2018 mas suficientes para MVP baseline.
2. **Licitações e Contratos — Portal Transparência DF (dados.df.gov.br):** API CKAN ativa, CSVs anuais 2020–2025, filtrar por DER-DF/SEMOB/DFTrans.
3. **Planos de Governo 2022 — TSE:** PDFs com URLs confirmadas (Ibaneis + Leandro Grass). Primeiro uso da Claude API para extração estruturada de promessas.

### Alternativas consideradas
- **DFTrans (linhas/frota):** Sem GTFS público, sem API — dados de linhas de ônibus não são acessíveis como dados abertos. Postergado para Bloco 3+, possivelmente via LAI.
- **TCDF / DODF:** Alto valor investigativo, mas dificuldade 4 (PDFs sem API). Reservados para aprofundamento após MVP.
- **IDE-DF (WFS):** Provável mas não confirmado diretamente — investigar `GetCapabilities` no Bloco 2 como alternativa ao shapefile de ciclovias desatualizado.

### Consequências
- ✅ MVP focado em ciclovias é viável com dados disponíveis
- ✅ Eixo "promessa vs. realidade" estabelecido desde o Bloco 2 (TSE + malha cicloviária)
- ⚠️ Módulo de transporte público (ônibus) não tem dados abertos adequados — maior gap do projeto
- ⚠️ Shapefile de ciclovias é de 2018; para dados atualizados precisará de IDE-DF/WFS ou LAI

### Próximos passos
Bloco 2: baixar malha cicloviária, visualizar no Streamlit, cruzar com licitações de DER-DF/SEMOB.

---

## ADR-003: Veredicto humano de execução das promessas (2026-05-02)

### Contexto
Com promessas extraídas por IA (TSE 2022) e licitações homologadas (DER-DF + SEMOB 2022–2025) na base, o passo seguinte é cruzar **cada promessa com cada contrato** e atribuir um veredicto. Há duas formas de fazer isso: cálculo automático (match fuzzy de palavras-chave) ou revisão manual.

O CLAUDE.md exige: "IA é inspeção, não fonte. Nunca publicar número gerado por IA sem validação humana." O cruzamento promessa↔contrato é exatamente o tipo de afirmação editorial que vai virar manchete — não pode ser automático.

### Decisão
- Veredicto registrado em `data/processed/tse/promessas_status.json`, versionado, com 4 valores possíveis: `encontrado` / `parcial` / `nao_encontrado` / `nao_aplicavel`.
- Match feito por prefixo da `descricao` da promessa (60 caracteres) — robusto a pequenas mudanças de extração da IA, mas estável o suficiente.
- Apenas Ibaneis recebe veredicto (mandato vigente). Grass marcado `nao_aplicavel`.
- Cada item carrega `contratos_relacionados` (lista de strings legíveis) e `nota` (justificativa do revisor).
- O dashboard exibe coluna "Execução (revisão manual)" na tabela e expander com as notas completas.

Veredicto inicial (2026-05-02) das 4 promessas de mobilidade ativa do Ibaneis 2022:
- Ciclovias alimentadoras (genérica): `nao_encontrado`
- 3 trechos nomeados (EPIA, Lago Sul, Lago Norte): `nao_encontrado`
- Bicicleta compartilhada: `nao_encontrado`
- Bicicletários/paraciclos: `parcial` (só paraciclos cobertos, contratado em 2025)

### Alternativas consideradas
- **Match automático por palavra-chave promessa↔contrato:** rejeitado. Falsos positivos altos (DF-205 e DF-473 têm "ciclovia" no objeto mas não correspondem a promessa nenhuma). O custo do erro editorial é alto demais.
- **Match assistido por IA com flag de revisão:** plausível para o futuro (centenas de promessas em 2026), mas overkill agora — temos apenas 4 promessas relevantes. Adicionar quando o volume justificar.
- **Salvar status no próprio `promessas_mobilidade.json`:** rejeitado para preservar a separação "extração da IA" vs. "validação humana". Arquivos separados, fontes de verdade distintas.

### Consequências
- ✅ Dashboard pode publicar veredicto "X de Y promessas executadas" com lastro humano.
- ✅ Audit trail claro: `_meta.revisor` + `data_revisao` + `metodo` + `limitacao` no JSON.
- ✅ Quando IA reextrair e mudar levemente o texto da `descricao`, o match por prefixo de 60 chars tende a sobreviver — se quebrar, a coluna de status mostra "—" (visível) em vez de silenciar.
- ⚠️ A revisão precisa ser refeita manualmente cada vez que novas licitações entrarem. Não é caro hoje (3 contratos), pode ficar caro depois — reavaliar quando o volume passar de ~20 contratos.
- ⚠️ Limitação herdada: filtro só captura DER-DF/SEMOB. Contratos de Novacap, GDF central, ou pavimentação urbana com ciclovia embutida ficam de fora. Documentado em `_meta.limitacao`.

### Próximos passos
- Testes em `tests/test_transparencia_licitacoes.py` (item 1.3 do PLANO-ELEITORAL-2026).
- Investigar despesas/empenhos pra fechar o ciclo licitação→pagamento (item 1.2).
- Deploy v0.1 no Streamlit Community Cloud (item 1.4).
