# Nexus ToolBox

Registro de ferramentas locais geradas ou reutilizadas para análises e validações.

| Data | Ferramenta | Objetivo | Entrada | Saída | Caminho |
|------|------------|----------|---------|-------|---------|
| 2026-04-03 | nx_agent_creation_checklist | Validar pré-requisitos de criação (Pessoa/Programa) e saúde sistêmica operacional | `--modo criacao --tipo pessoa|programa`, `--modo saude-sistema`, `--format`, `--validate-purpose`, `--nome`, `--proposito`, `--contexto` | `ready_for_creation` (criação) / `system_healthy` (saúde), checks detalhados e exit code (0/2) | `tools/nx_agent_creation_checklist.py` |
| 2026-04-03 | analyze_svg | Extrair conteúdo textual de SVG e gerar relatório técnico para análise arquitetural | `-SvgPath <arquivo.svg>`, `-OutPath <relatorio.md>` | Relatório Markdown com strings únicas, amostra por palavras-chave e conteúdo geral | `scripts/temp_tools/analyze_svg.ps1` |
| 2026-04-03 | monitor_creation_flow | Monitorar travamentos do fluxo Flynn -> Arquiteto -> Oráculo -> Zelador via logs recentes | --lookback-minutes, --stall-minutes, --containers, --follow, --interval-seconds | Relatório textual com estados por container e exit code (0 saudável / 2 travamento) | scripts/temp_tools/monitor_creation_flow.py |
| 2026-04-03 | ollama_local_benchmark | Validar latência e resposta de modelos locais no `infra-ollama` via chamadas diretas | `ollama pull`, `ollama list`, `POST /api/generate` | Confirmação de modelo instalado, resposta correta e latência cold/warm por modelo | `infra/docker-compose-core-infra.yml` + `infra-ollama` |
| 2026-04-03 | cpf_model_benchmark | Medir o tempo de resposta dos modelos locais com um prompt fechado do CPF | `python scripts/temp_tools/cpf_model_benchmark.py` | Tabela com latência e classificação retornada por modelo | `scripts/temp_tools/cpf_model_benchmark.py` |
| 2026-04-04 | bulk_logging_fix | Aplicar padronização de logging (`basicConfig` protegido, `logger.propagate=False`, `NEXUS_UVICORN_ACCESS_LOG`) em lote nos `api.py` dos agentes | Execução local do script sem argumentos | Arquivos `agents/**/api.py` atualizados para reduzir duplicidade de logs | `scripts/temp_tools/_bulk_logging_fix.py` |
| 2026-04-06 | nx_clear_queue | Limpar fila de missões via contrato HTTP (`/fila/limpar`) em qualquer agente por URL (com modo em lote para core) | `--url <base_url>` (repetível), `--all-core`, `--include-history` | JSON com endpoint aplicado por agente, status e tentativas de fallback | `tools/nx_clear_queue.py` |
| 2026-04-06 | smoke_core_runtime | Executar smoke cross-agent do core (health, disparo `POST /missao`, `/tarefas`, `/ultima-execucao` e status de missão quando disponível) | `--timeout`, `--wait-seconds` | Relatório JSON por agente (`health_ok`, `post_ok`, `tarefas_ok`, `mission_status`) e exit code `0` (ok) / `2` (falha) | `scripts/temp_tools/smoke_core_runtime.py` |

