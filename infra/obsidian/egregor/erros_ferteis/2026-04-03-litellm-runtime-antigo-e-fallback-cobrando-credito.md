# 2026-04-03 — LiteLLM runtime antigo e fallback cobrando crédito

## Sintoma
O Flynn reportava erro de créditos insuficientes e ainda tentava fallback para grupos antigos como `flynn-fallback`, mesmo após o repositório ter sido atualizado para modo local.

## Causa raiz
O container `infra-litellm` estava rodando com configuração/runtime antigo ou não alinhado com o arquivo local do workspace.

## Aprendizado coletivo
1. Não validar comportamento local supondo que o container já leu o arquivo atualizado.
2. Quando o objetivo for execução local, preferir Ollama direto em vez de depender de LiteLLM.
3. Sempre confirmar `docker inspect`, `ps` e logs do container antes de concluir que a configuração nova entrou em vigor.
4. Registrar cold start vs warm start para não confundir latência inicial com falha funcional.

## Regra preventiva
- Se a necessidade for apenas local, usar `infra-ollama` e aliases locais.
- Manter LiteLLM como opcional/legacy até existir necessidade real de multi-provider.
- Nunca assumir que um fallback group antigo foi eliminado sem validar runtime.

## Resultado aplicado
O stack local de Ollama foi validado diretamente, com modelos baixados no container e chamadas diretas respondendo com sucesso.
