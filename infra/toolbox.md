# Nexus ToolBox

Registro de ferramentas locais geradas ou reutilizadas para análises e validações.

| Data | Ferramenta | Objetivo | Entrada | Saída | Caminho |
|------|------------|----------|---------|-------|---------|
| 2026-04-03 | nx_agent_creation_checklist | Validar pré-requisitos de criação (Pessoa/Programa) e saúde sistêmica operacional | `--modo criacao --tipo pessoa|programa`, `--modo saude-sistema`, `--format`, `--validate-purpose`, `--nome`, `--proposito`, `--contexto` | `ready_for_creation` (criação) / `system_healthy` (saúde), checks detalhados e exit code (0/2) | `tools/nx_agent_creation_checklist.py` |
| 2026-04-03 | analyze_svg | Extrair conteúdo textual de SVG e gerar relatório técnico para análise arquitetural | `-SvgPath <arquivo.svg>`, `-OutPath <relatorio.md>` | Relatório Markdown com strings únicas, amostra por palavras-chave e conteúdo geral | `scripts/temp_tools/analyze_svg.ps1` |

