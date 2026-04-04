# 2026-04-03 — Flynn local runtime estável (delegação, health e tokens)

## Resumo
Foi consolidado o modo local de operação do Flynn com inferência via Ollama direto, delegação canônica para o Zelador e telemetria de tokens explícita.

## Marco técnico
- Delegação Flynn → Zelador estabilizada via `POST /missao`.
- `infra_status` alinhado ao modo local (LiteLLM opcional).
- Tokens de missão expostos com breakdown e semântica de custo local.
- Logs de conclusão com linha compacta para auditoria rápida.

## Guardrail operacional
Após rebuild de container, realizar readiness gate (`GET /health`) antes de testes funcionais para evitar falso erro de conexão.

## Impacto
Redução de falsos diagnósticos, eliminação de `404` de delegação e melhor rastreabilidade de consumo de tokens em ajustes de runtime.
