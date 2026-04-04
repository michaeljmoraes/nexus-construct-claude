# 2026-04-03 — Rebuild sem readiness e erro transitório de conexão

## Sintoma
Após `docker compose up -d --build`, chamadas imediatas de `Invoke-RestMethod` para o Flynn retornavam:

`The underlying connection was closed: The connection was closed unexpectedly.`

## Causa raiz
Missão enviada antes da API concluir readiness total (startup ainda em progresso).

## Aprendizado coletivo
1. Não usar primeira resposta de rede pós-rebuild como diagnóstico final.
2. Sempre aplicar polling de `GET /health` antes de enviar `POST /missao`.
3. Diferenciar falha transitória de startup de regressão funcional real.

## Regra preventiva
Fluxo obrigatório pós-rebuild:
1. `docker compose up -d --build` no stack afetado
2. polling de `/health` até `status` válido
3. só então executar teste funcional (`/missao`, endpoints críticos)

## Resultado aplicado
Com readiness gate ativo, as chamadas voltaram estáveis e as missões do Flynn completaram normalmente.
