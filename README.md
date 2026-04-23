# 🏙️ Cidade Aberta

> Observatório de mobilidade urbana brasileira. Usa dados abertos + IA pra fiscalizar contratos, tarifas, promessas de campanha e execução de infraestrutura cicloviária e de transporte público.

**One-liner:** _Serenata de Amor aplicada à mobilidade urbana — começando pelo DF, chegando ao Brasil._

---

## Status

Em concepção. Primeira release (v0.1) prevista pra **final de maio de 2026**: dashboard público de ciclovias DF (prometido vs. executado).

## Escopo em escada

| Mês | Foco | Entregável |
|---|---|---|
| 1 (maio/26) | Ciclovias DF: prometidas vs. executadas | Dashboard público v0.1 |
| 2 (junho/26) | Tarifa + subsídio + reajuste de ônibus DF | v0.2 + matéria parceira |
| 3 (julho/26) | Alertas automáticos via IA (contratos e promessas) | v0.3 |
| 4–5 | Primeiros pagantes (jornalismo + mandato) | R$ 800–1.500/mês |
| 6 | Expansão pra 2ª cidade | v0.4 multi-cidade |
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
- **Storage v0.1:** SQLite (arquivo local no repo)
- **Storage v0.3+:** PostgreSQL + PostGIS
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

## Licença

MIT pro código. Dados são de fontes públicas e mantidos rastreáveis à origem.
