# 2026-04-03 — Ollama local benchmark e lição de latência

## Contexto
Foi criado e validado um stack local de Ollama para substituir o uso local de LiteLLM quando a necessidade é apenas inferência local e custo zero.

## Modelos validados
- `qwen2.5:7b`
- `deepseek-coder:6.7b`
- `mistral:7b`
- `phi3:mini`

## Resultado prático
- `qwen2.5:7b` foi o baseline geral mais rápido no ambiente atual.
- `deepseek-coder:6.7b` respondeu corretamente, porém com latência maior.
- `mistral:7b` e `phi3:mini` também responderam corretamente, mas ficaram mais lentos que o baseline.

## Lição persistida
Sempre separar cold start de warm start antes de concluir que um modelo local está ruim. Para inferência local, Ollama direto é preferível a LiteLLM quando o objetivo é simplicidade e custo zero.
