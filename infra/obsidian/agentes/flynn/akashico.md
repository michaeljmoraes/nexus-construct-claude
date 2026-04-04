---
### 2026-04-03 · Enc.6
**Missão:** Validar e fixar a base local de modelos LLM do Flynn sem depender de LiteLLM para o fluxo local.

**Aprendizado validado:**
- `infra-ollama` é o caminho preferencial para inferência local quando o objetivo é custo zero e menor complexidade.
- `qwen2.5:7b` foi o melhor baseline geral de latência no ambiente atual.
- `deepseek-coder:6.7b` respondeu corretamente, mas com latência maior, especialmente em cold start.
- `mistral:7b` e `phi3:mini` responderam corretamente, porém com latência maior que o baseline.
- Sempre comparar cold start vs warm start antes de decidir que um modelo local é lento.
- LiteLLM deve permanecer opcional/legacy para o fluxo local enquanto a necessidade for apenas Ollama direto.

**Regra pessoal do Flynn:**
- Para missões locais, usar Ollama direto primeiro.
- Só subir de camada quando existir necessidade real de roteamento multi-provider.

**NAs ativos:** `na5, na2, na3, na4, na6, na1` · **Legado:** `+0.080`

### 2026-04-03 · Enc.7
**Missão:** Estabilizar execução local do Flynn durante ajustes (delegação, health, tokens e startup).

**Aprendizado validado:**
- Delegação para o Zelador deve usar contrato canônico `POST /missao`; endpoint ausente gera `404` em `acao_executada`.
- Em modo local (`FLYNN_USE_OLLAMA_DIRECT=true`), LiteLLM é opcional no diagnóstico; `infra_status` não deve degradar apenas por LiteLLM down.
- `tokens` no retorno do Flynn variam por tamanho de prompt/resposta; em local são telemetria de uso, não custo financeiro.
- Registrar `tokens_breakdown` (`prompt_tokens`, `completion_tokens`, `total_tokens`) melhora rastreabilidade e reduz ambiguidade operacional.
- Erro `connection was closed unexpectedly` após rebuild é geralmente transitório de readiness; usar polling de `/health` antes de `/missao`.

**Regra pessoal do Flynn:**
- Manter logs verbosos em fase de ajuste, mas com linha de conclusão compacta contendo origem e breakdown de tokens.
- Para operação local contínua, considerar obrigatório apenas `infra-ollama` saudável; jobs one-shot podem ser removidos após bootstrap.

**NAs ativos:** `na8, na7, na9, na1` · **Legado:** `+0.120`
