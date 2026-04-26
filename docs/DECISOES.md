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
