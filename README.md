# 🏙️ Cidade Aberta

> Observatório de mobilidade urbana brasileira. Usa dados abertos + IA pra fiscalizar contratos, tarifas, promessas de campanha e execução de infraestrutura cicloviária e de transporte público.

**One-liner:** _Serenata de Amor aplicada à mobilidade urbana — começando pelo DF, chegando ao Brasil._

---

## Status

Em concepção. v0.1 (maio/2026) trouxe o observatório de ciclovias e promessas; v0.2 (em desenvolvimento) adiciona o **mapa cidadão**: relatos de problemas urbanos georreferenciados, com engajamento e amplificação em redes sociais.

## Escopo em escada

| Mês | Foco | Entregável |
|---|---|---|
| 1 (maio/26) | Ciclovias DF: prometidas vs. executadas | Dashboard público v0.1 |
| 1.5 (maio/26) | **Mapa cidadão de problemas urbanos** | v0.2 — pivô para coleta participativa |
| 2 (junho/26) | Tarifa + subsídio + reajuste de ônibus DF | v0.3 + matéria parceira |
| 3 (julho/26) | Alertas automáticos via IA (contratos e promessas) | v0.4 |
| 4–5 | Primeiros pagantes (jornalismo + mandato) | R$ 800–1.500/mês |
| 6 | Expansão pra 2ª cidade | v0.5 multi-cidade |
| 7–8 | Consolidação comercial + 1º grant | R$ 2k/mês recorrente |

## Princípios

1. **Dados abertos primeiro.** Todo dado exibido é verificável e rastreável à fonte pública.
2. **Público por padrão, pago pela profundidade.** Dashboard grátis; API, relatórios e acesso antecipado pagos.
3. **Alma política, forma rigorosa.** Tem posição (direito à cidade), não improvisa em dado.
4. **Começar absurdamente estreito.** 1 cidade, 1 modal, 1 tipo de dado. Depois escala.
5. **Construir em público.** Newsletter + threads com achados e metodologia.

---

## Stack

- **Linguagem:** Python 3.12
- **Gestão:** `uv` (pra deps e venv)
- **Geo:** GeoPandas, Shapely, Folium
- **ETL:** pandas, requests, BeautifulSoup4, pdfplumber
- **Storage v0.1:** parquet/JSON versionados em `data/processed/` (read-only)
- **Storage v0.2 (mapa cidadão):** Supabase (Postgres + Auth + Storage) para conteúdo gerado por usuário
- **Storage v0.4+:** PostgreSQL + PostGIS self-hosted (caso volume justifique)
- **Auth (mapa cidadão):** Supabase Auth (magic link por e-mail; Google OAuth opcional)
- **Social outbound:** Bluesky (`atproto`) + Mastodon (`Mastodon.py`)
- **IA:** Claude API (Sonnet) pra extração de texto (promessas, anomalias em contratos)
- **App v0.1:** Streamlit (grátis, fácil de publicar)
- **Publicação futura:** Vercel (site estático) + Railway/Fly (app)
- **Qualidade:** `ruff` (lint+format), `mypy`, `pytest`, pre-commit

## Estrutura do repo

```
cidade-aberta/
├── README.md
├── CLAUDE.md                  # contexto persistente pro Claude Code
├── pyproject.toml             # uv + ruff + mypy + pytest
├── .pre-commit-config.yaml
├── .gitignore
├── data/
│   ├── raw/                   # dados baixados (nunca editar manualmente)
│   ├── interim/               # limpeza intermediária
│   └── processed/             # prontos pra análise/app
├── docs/
│   ├── FONTES-DE-DADOS.md     # catálogo de fontes (saída do Bloco 1)
│   ├── METODOLOGIA.md
│   └── DECISOES.md            # ADRs leves
├── notebooks/
│   └── 01-ciclovias-df-baseline.ipynb
├── src/cidade_aberta/
│   ├── __init__.py
│   ├── ingest/                # scrapers/downloaders por fonte
│   ├── transform/             # limpeza e padronização
│   ├── analysis/              # comparações promessa vs. execução
│   ├── ai/                    # prompts e chamadas ao Claude
│   └── viz/                   # mapas e gráficos reutilizáveis
├── app/
│   └── streamlit_app.py
└── tests/
```

## Getting started

```bash
# instalar uv se ainda não tiver
curl -LsSf https://astral.sh/uv/install.sh | sh

# clonar e entrar
git clone git@github.com:<user>/cidade-aberta.git
cd cidade-aberta

# sync deps
uv sync

# rodar testes
uv run pytest

# rodar app
uv run streamlit run app/streamlit_app.py
```

## Deploy (Streamlit Community Cloud)

O dashboard v0.1 está pronto pra publicação gratuita no Streamlit Community Cloud.

**Pré-requisitos:**
- Repositório no GitHub (público ou privado).
- Conta no [share.streamlit.io](https://share.streamlit.io) ligada à conta do GitHub.

**Passo a passo:**
1. `git push` da branch atual pro GitHub.
2. Em [share.streamlit.io](https://share.streamlit.io), clicar em **New app**.
3. Selecionar:
   - **Repository:** `<seu-user>/cidade-aberta`
   - **Branch:** `master`
   - **Main file path:** `app/streamlit_app.py`
   - **Python version:** 3.12
4. Clicar em **Deploy**. O cold start leva ~3–5 min (instala deps + faz primeiro fetch da malha SEMOB).

**Arquivos relevantes pro deploy** (já versionados):
- `requirements.txt` — deps de runtime (snapshot achatado de `pyproject.toml` sem libs de dev/ingest).
- `pyproject.toml` — fonte canônica, com `[build-system]` hatchling pra instalar o pacote local.
- `.streamlit/config.toml` — habilita `enableStaticServing` (pra servir o PDF original do plano de governo).
- `app/static/ibaneis_plano_gov_2022.pdf` — plano de governo Ibaneis 2022 (TSE), 72 págs.
- `data/processed/**/*.parquet` e `*.json` — base já processada; o app não baixa dados do TSE/Transparência em runtime.

**O que o app baixa em runtime** (cacheado após primeira chamada):
- Malha cicloviária SEMOB (`dados.df.gov.br`, ~6 MB).
- OpenStreetMap via Overpass (opcional, com timeout de 15s e fallback gracioso se mirrors estiverem fora).

## Mapa cidadão (v0.2)

A página default do app — `Reportar problema` — usa Supabase como backend para conteúdo gerado por usuário. Para rodar localmente ou publicar:

1. **Provisionar Supabase** (free tier, região `sa-east-1` recomendada):
   - SQL Editor → executar `supabase/migrations/0001_initial.sql`.
   - Storage → criar bucket `report-photos` (public read, 5 MB max, mime `image/jpeg|png|webp`).
   - Authentication → habilitar provider Email; opcionalmente Google OAuth.

2. **Configurar secrets** (copiar `.env.example` → `.env` e/ou `.streamlit/secrets.toml.example` → `.streamlit/secrets.toml`):
   - `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_KEY`
   - `APP_PUBLIC_URL` (URL pública do app, usada nos posts sociais)
   - `BSKY_HANDLE`, `BSKY_APP_PASSWORD` (App Password, NÃO senha principal)
   - `MASTODON_INSTANCE`, `MASTODON_TOKEN`
   - `MODERATOR_EMAILS` (lista separada por vírgula)
   - Defaults `BSKY_DRY_RUN=1` e `MASTODON_DRY_RUN=1` evitam posts reais em dev.

3. **Em produção (Streamlit Cloud):** colar o mesmo conteúdo em Settings → Secrets na UI do app.

Detalhes em `docs/DECISOES.md` (ADR-004) e `supabase/migrations/0001_initial.sql`.

## Licença

MIT pro código. Dados são de fontes públicas e mantidos rastreáveis à origem.
