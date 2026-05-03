# CLAUDE.md — Contexto persistente pro Claude Code

Este arquivo é lido automaticamente pelo Claude Code sempre que ele abrir o repo. Se você está lendo isso como IA, **siga estas regras durante toda a sessão**.

---

## 1. O que é o projeto

**Cidade Aberta** é um observatório de mobilidade urbana brasileira que cruza dados abertos (contratos, licitações, planos de governo, execução de infraestrutura) para fiscalizar promessas vs. realidade, começando pelo Distrito Federal. Inspirado na Operação Serenata de Amor, mas aplicado a ciclovia, ônibus, tarifa e subsídio.

**Monetização prevista:** jornalismo investigativo B2B, assessoria parlamentar progressista, consultoria pra ONGs, grants institucionais. Foco em R$ 2k/mês recorrente até dez/2026.

**Ver `README.md`** pro roadmap em escada e stack completa.

## 2. Quem é o mantenedor

Cientista/engenheiro de dados, mora em Brasília, milita na esquerda, anda de bike todo dia. Experiente em Python, pandas, ETL. Novo em: GeoPandas aplicado a mobilidade, Streamlit em produção, Claude API estruturada.

**Implicações pro Claude Code:**
- Não precisa explicar Python básico. Pode explicar convenções de GeoPandas/PostGIS quando elas fugirem do óbvio.
- Prefere código claro e direto a cleverness. Se tiver dúvida entre "elegante" e "legível", escolhe legível.
- Comentários em inglês no código. Docstrings curtas. README e docs podem ser em PT-BR.
- Commits em inglês, no estilo _Conventional Commits_ (`feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `chore:`).

## 3. Princípios de engenharia (não-negociáveis)

1. **Rastreabilidade de dado.** Todo dado processado tem que ter metadata: fonte (URL), data_coleta, hash_arquivo_original. Se não tiver, é bug.
2. **Reprodutibilidade.** Scripts de ingest precisam rodar do zero com `uv run python -m cidade_aberta.ingest.<fonte>` e produzir o mesmo output dado o mesmo input.
3. **Dados brutos são imutáveis.** `data/raw/` nunca é editado manualmente nem sobrescrito sem versionar. Se precisa limpar, o output vai em `data/interim/`.
4. **Testes onde dói.** Não precisa de cobertura de 90%. Precisa de teste nas funções de parsing (regex, extração de PDF, match fuzzy entre promessa e execução), porque é lá que bug silencia.
5. **IA é inspeção, não fonte.** Claude API extrai estrutura de texto bruto (ex.: promessas de planos de governo), mas o output é sempre revisado e versionado. Nunca publicar número gerado por IA sem validação humana.
6. **Secrets fora do repo.** Chave da Claude API, credenciais de scraping (se houver), tudo em `.env` (gitignored) + `.env.example` versionado.

## 4. Convenções de código

- **Formatter/linter:** `ruff` (format + check). Roda no pre-commit e em CI.
- **Tipagem:** `mypy` estrito em `src/cidade_aberta/`. Notebooks não precisam.
- **Estrutura de módulo:** cada fonte de dado tem seu módulo em `src/cidade_aberta/ingest/<fonte>.py`. Função pública: `fetch() -> Path` e `parse(path: Path) -> pd.DataFrame | gpd.GeoDataFrame`.
- **Nomenclatura:** snake_case em Python; kebab-case em nomes de arquivo de dados; colunas de DataFrame em snake_case e **em português** (porque a fonte é brasileira e ajuda leitura).
- **Paths:** sempre `pathlib.Path`, nunca strings. Constantes de path centralizadas em `src/cidade_aberta/paths.py`.
- **Config:** `pydantic-settings` pra variáveis de ambiente.

## 5. Workflow com o mantenedor

- **Sempre proponha antes de refatorar.** Esse projeto é uma escada — começar simples, escalar depois. Não abstraia cedo.
- **Pergunte antes de adicionar dependências.** Stack é enxuta de propósito. Se precisa de uma lib nova, justifique em 2 linhas.
- **Pequenos PRs (ou pequenos commits).** Um commit = uma mudança coerente. Nada de commit megalômano.
- **Quando terminar um bloco de trabalho, escreva um resumo em `docs/DECISOES.md`** no formato ADR leve: contexto, decisão, alternativas consideradas, consequências.

## 6. O que evitar

- **Frameworks pesados.** Nada de Django, FastAPI, Airflow nesta fase. Streamlit + scripts Python simples bastam.
- **Abstração prematura.** Classe base `Fonte` com 5 subclasses no dia 1 é overkill. Módulos planos até sentir repetição real.
- **Dependências com licença não-permissiva** em código core. OK em dev deps.
- **Publicar números sem validação.** Se um bloco de análise gera um número ("DF tem X km de ciclovia executada"), o PR tem que incluir o link pra fonte primária e o script que reproduz o cálculo.

## 7. Fontes de dados (referência)

O Bloco 1 vai mapear e validar cada uma. Provisoriamente:

| Fonte | URL | O que esperamos |
|---|---|---|
| Portal Transparência DF | https://www.transparencia.df.gov.br/ | Contratos, despesas |
| DFTrans | https://www.dftrans.df.gov.br/ | Tarifas, linhas, frota |
| SIG-DF (Geoportal) | https://www.geoportal.seduh.df.gov.br/ | Shapefiles de ciclovia e infra |
| TCDF | https://www.tc.df.gov.br/ | Julgados de contas, auditoria |
| CLDF | https://www.cl.df.gov.br/ | Projetos de lei, comissões |
| Diário Oficial DF | https://dodf.df.gov.br/ | Publicações oficiais |
| TSE | https://divulgacandcontas.tse.jus.br/ | Planos de governo 2022 |

Ver `docs/FONTES-DE-DADOS.md` (a ser criado no Bloco 1) pro catálogo validado.

## 8. Primeira sessão de trabalho (Bloco 1)

Ver `docs/BLOCO-1.md` pra checklist detalhada. Em resumo:

1. Inicializar projeto com `uv init`.
2. Configurar `pyproject.toml`, `ruff`, `mypy`, `pytest`, pre-commit.
3. Criar estrutura de pastas (`data/`, `docs/`, `src/cidade_aberta/`, `notebooks/`, `app/`, `tests/`).
4. Popular `.gitignore` e `.env.example`.
5. Explorar manualmente as 7 fontes acima e preencher `docs/FONTES-DE-DADOS.md`.
6. Commitar tudo com histórico limpo.

**Tempo previsto:** 90 minutos (bloco FocusMate).

**Não ir além do escopo do Bloco 1.** O Bloco 2 (baixar e visualizar ciclovias DF) é outro dia. Resista à tentação de adiantar.

## 9. Mapa cidadão (v0.2) — moderação e tom

A partir do v0.2 o app aceita **conteúdo gerado por usuário** (reports de problemas urbanos com foto, comentários e upvotes). Isso muda algumas regras:

- **Conteúdo de usuário não é dado oficial.** Reports cidadãos são uma terceira camada de verdade, ao lado de "promessas" (TSE) e "execução oficial" (SEMOB/DER). Não embaralhe os dois — sempre identificar a origem nas visualizações.
- **Moderação em v0.2 é reativa, não proativa.** Sem detecção automática de PII, hate speech ou spam. Mitigações de v0.2: OAuth obrigatório (anti-spam), rate limit DB (3 reports/h/usuário), allowlist de moderadores via `MODERATOR_EMAILS`, hint visível pra evitar rostos/placas em fotos. Investir em moderação proativa só quando volume justificar.
- **Tom da voz social do projeto:** factual e neutro. Posts no Bluesky/Mastodon devem informar o problema (categoria, local, link), nunca atacar pessoas ou partidos. Princípio: "alma política, forma rigorosa". Edits aprovados em `src/cidade_aberta/social/__init__.py::report_caption`.
- **Privacidade da foto:** Pillow re-encoda em JPEG e remove EXIF (GPS, modelo da câmera, serial). Não armazenamos IP nem user-agent do reporter. O `user_id` (Supabase auth UUID) é interno; a UI mostra apenas `reporter_display_name`.
- **Service role key (`SUPABASE_SERVICE_KEY`) bypassa RLS.** Nunca importar do código que roda no Streamlit (frontend); usar só em scripts CLI/notebooks de moderação.

Ver `docs/DECISOES.md` ADR-004 para a decisão completa do pivot.
