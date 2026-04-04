# 2026-04-03 — Flynn/Zelador estabilizados em modo local

## Contexto
Durante ajustes de runtime, o Flynn apresentava sintomas operacionais mistos: delegação com `404`, `infra_status` degradado no modo local e dúvida recorrente sobre significado de tokens.

## Correções aplicadas
- Zelador passou a responder contrato canônico `POST /missao` para delegação operacional do Flynn.
- `infra_status` do Flynn em modo local passou a tratar LiteLLM como opcional quando `FLYNN_USE_OLLAMA_DIRECT=true`.
- Resposta da missão do Flynn passou a incluir:
  - `tokens_info` (origem, semântica de custo)
  - `tokens_breakdown` (`prompt_tokens`, `completion_tokens`, `total_tokens`)
- Log de conclusão de missão ficou compacto e auditável com breakdown de tokens.

## Resultado validado
- `acao_executada` retornando `status_code=200` para delegação ao Zelador.
- `infra_status` coerente com modo local.
- Telemetria de tokens explícita, sem confusão entre uso e custo.

## Lição operacional
Em modo local do Flynn, inferência via Ollama direto deve ser padrão; LiteLLM permanece opcional para casos que realmente exijam roteamento multi-provider.
