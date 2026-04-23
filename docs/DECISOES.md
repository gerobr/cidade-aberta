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
