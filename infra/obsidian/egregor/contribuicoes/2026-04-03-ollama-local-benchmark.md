# 2026-04-03 — Ollama local benchmark e baseline de latência

## Contexto
Foi validado um stack local de Ollama separado do LiteLLM para reduzir custo, dependência de provider e complexidade operacional.

## Resultados validados
- `qwen2.5:7b` respondeu corretamente com melhor latência geral no ambiente atual.
- `deepseek-coder:6.7b` respondeu corretamente, mas com latência maior, especialmente em cold start.
- `mistral:7b` respondeu corretamente, com latência superior ao baseline.
- `phi3:mini` respondeu corretamente, porém foi o modelo mais lento no ambiente atual.

## Regra de uso
- Para inferência local, preferir `infra-ollama` direto quando não houver necessidade real de roteamento multi-provider.
- Tratar `qwen2.5:7b` como baseline geral para resposta rápida.
- Usar `deepseek-coder:6.7b` quando a tarefa for de código/diagnóstico técnico e a latência maior for aceitável.
- Medir sempre cold start vs warm start antes de concluir que um modelo é inadequado.

## Lição persistida
LiteLLM deve ser tratado como camada opcional/legacy para o fluxo local; Ollama direto é a rota preferencial quando o objetivo é custo zero e menor complexidade.
