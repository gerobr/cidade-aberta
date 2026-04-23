# Bloco 1 — Setup do repo + catálogo de fontes

**Duração:** 90 minutos (FocusMate)
**Objetivo único:** repo inicializado + `docs/FONTES-DE-DADOS.md` preenchido.

---

## Checklist de setup (30 min)

- [ ] `uv init cidade-aberta --package` (se começar do zero) — ou `uv init` na raiz se já clonou um repo vazio.
- [ ] Adicionar Python 3.12 em `.python-version`.
- [ ] `pyproject.toml`: adicionar deps iniciais
  - Runtime: `pandas`, `geopandas`, `requests`, `beautifulsoup4`, `pdfplumber`, `folium`, `streamlit`, `pydantic-settings`, `anthropic`
  - Dev: `ruff`, `mypy`, `pytest`, `pre-commit`, `ipykernel`, `jupyter`
  - Rodar com `uv add <pkg>` e `uv add --dev <pkg>`.
- [ ] Configurar `ruff` em `pyproject.toml` (line-length 100, target-version py312, select E,F,I,N,W,UP,B,SIM).
- [ ] Configurar `mypy` em `pyproject.toml` (strict = true, exclude notebooks).
- [ ] Criar `.pre-commit-config.yaml` com hooks pra ruff format, ruff check, end-of-file-fixer, trailing-whitespace, check-yaml.
- [ ] Rodar `uv run pre-commit install`.
- [ ] Criar `.gitignore` cobrindo: `.venv/`, `.env`, `__pycache__/`, `*.pyc`, `.ipynb_checkpoints/`, `data/raw/*` (exceto `.gitkeep`), `data/interim/*` (exceto `.gitkeep`), `data/processed/*.parquet`, `.DS_Store`.
- [ ] Criar `.env.example` com `ANTHROPIC_API_KEY=` e comentário "copiar pra .env e preencher".
- [ ] Criar estrutura de pastas e `.gitkeep` nas vazias:

```
data/raw/.gitkeep
data/interim/.gitkeep
data/processed/.gitkeep
docs/
notebooks/
src/cidade_aberta/__init__.py
src/cidade_aberta/ingest/__init__.py
src/cidade_aberta/transform/__init__.py
src/cidade_aberta/analysis/__init__.py
src/cidade_aberta/ai/__init__.py
src/cidade_aberta/viz/__init__.py
src/cidade_aberta/paths.py
app/streamlit_app.py
tests/__init__.py
tests/test_smoke.py
```

- [ ] `src/cidade_aberta/paths.py`: constantes `ROOT`, `DATA_RAW`, `DATA_INTERIM`, `DATA_PROCESSED`, `DOCS` como `pathlib.Path` relativos ao root do repo.
- [ ] `tests/test_smoke.py`: 1 teste trivial (`def test_imports(): import cidade_aberta`) pra confirmar que o package importa.
- [ ] Rodar `uv run pytest` e `uv run ruff check .` — ambos verdes.
- [ ] Primeiro commit: `chore: initial project scaffold`.

## Catálogo de fontes (50 min)

Preencher `docs/FONTES-DE-DADOS.md` seguindo o template abaixo. Visitar cada URL manualmente, explorar por 5–7 min, preencher as colunas. **Não baixar dados ainda** — isso é Bloco 2.

### Template (`docs/FONTES-DE-DADOS.md`)

```markdown
# Fontes de Dados — Cidade Aberta

Última atualização: YYYY-MM-DD

## Critérios de avaliação

- **Formato:** CSV, JSON, API REST, HTML (scrape), PDF, Shapefile/GeoJSON, Planilha
- **Frequência:** tempo-real, diário, semanal, mensal, anual, estático
- **Dificuldade de ingest (1–5):** 1 = download direto em formato aberto; 5 = PDF escaneado com OCR + parsing
- **Prioridade (1–3):** 1 = essencial pro MVP v0.1; 2 = v0.2; 3 = v0.3+

## Catálogo

### 1. Portal Transparência DF
- **URL:** https://www.transparencia.df.gov.br/
- **Dado relevante:** contratos, licitações, despesas por órgão (DER-DF, SEMOB, DFTrans)
- **Formato:** (preencher)
- **Frequência:** (preencher)
- **Requer login?:** (preencher)
- **Tem API?:** (preencher)
- **Dificuldade:** (1–5)
- **Prioridade:** (1–3)
- **Notas:** (livre)

### 2. DFTrans
[...]

### 3. SIG-DF / Geoportal
[...]

### 4. TCDF
[...]

### 5. CLDF
[...]

### 6. Diário Oficial DF
[...]

### 7. TSE (planos de governo 2022)
[...]

## Conclusões do Bloco 1

- Top 3 fontes pra atacar no Bloco 2 (ordem de trabalho):
  1.
  2.
  3.
- Principais riscos/obstáculos identificados:
- Próxima decisão a tomar:
```

## Commit final

- [ ] `docs: add initial data-source catalog (bloco 1)`
- [ ] Escrever em `docs/DECISOES.md` (ADR leve):
  - **Contexto:** por que começamos mapeando 7 fontes antes de baixar qualquer coisa.
  - **Decisão:** ordem de ataque escolhida (top 3).
  - **Consequências:** o que vira Bloco 2.

## Critério de sucesso do Bloco 1

Se ao fim dos 90 min você tem:
- Repo rodando com `uv run pytest` verde,
- `pre-commit` instalado,
- 7 fontes avaliadas em `docs/FONTES-DE-DADOS.md`,
- Top 3 definido,

**o bloco foi ✅.** Fecha o laptop, vai pro check-in noturno com o coach.

Se travar em setup e não chegar nas fontes, **documente onde travou** em `docs/DECISOES.md` e avise no check-in. Setup resolvido = metade da batalha.
