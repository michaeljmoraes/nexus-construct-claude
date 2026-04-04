# CPF Keywords — Flynn

Base inicial persistida para o classificador do CPF.

## Estratégia

- Classificação primária por keywords em memória.
- Persistência de mudanças no vault do Obsidian.
- Fallback para `deepseek-coder:6.7b` quando não houver match confiável.

## Categorias seed

- **deterministica**: operações, health, logs, estado, persistência, execução simples.
- **cognitiva**: análise, decisão, estratégia, comparação, criação, síntese.
- **ambigua**: pedidos vagos, sem contexto, genéricos ou multifinalidade.

## Regra operacional

Quando um agente acrescentar novos termos, o runtime deve persistir em `/vault/agentes/flynn/cpf_keywords.yaml` e espelhar o resumo neste note.