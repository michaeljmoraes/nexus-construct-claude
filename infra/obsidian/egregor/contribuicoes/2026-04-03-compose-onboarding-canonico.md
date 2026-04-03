# Contribuição Egregor — Compose Onboarding Canônico

Data: 2026-04-03
Agente/Origem: Operação Flynn + Arquiteto + Zelador
Tipo: hardening operacional / anti-regressão

## Missão
Eliminar regressão de nomenclatura e agrupamento Compose no onboarding de agentes de teste.

## Problema observado
- Novos agentes de teste podiam nascer no projeto Docker Compose `onboarding` (incorreto), em vez de `nexus-onboarding`.
- Parte do fluxo ainda referenciava arquivo legado `infra/docker-compose-nexus-onboarding.yml`.
- Em alguns pontos aparecia `nexus.agent_class=pessoa` em vez de `person`.

## Correções persistidas
1. Arquivo canônico definido e aplicado:
   - `infra/docker-compose-onboarding.yml`
2. Arquivo legado removido do fluxo:
   - `infra/docker-compose-onboarding.yml`
3. Zelador ajustado para implantação canônica:
   - `com.docker.compose.project=nexus-onboarding`
   - `com.docker.compose.service=<service_slug>`
4. Registry/compose render padronizados:
   - `name: nexus-onboarding`
   - `nexus.agent_class=person`
   - `container_name=person-*`

## Evidência de validação
- Criação real via Flynn do `AgenteTeste13`.
- Container resultante: `person-agenteteste13`.
- `docker inspect` confirmou `com.docker.compose.project=nexus-onboarding`.
- `GET /health` retornou 200.

## Regra anti-regressão
Sempre validar pós-criação de agente de teste:
1. `docker inspect <container>` com compose project `nexus-onboarding`
2. `GET /health` 200
3. Registro em `infra/onboarding_registry.json` e compose canônico atualizado
