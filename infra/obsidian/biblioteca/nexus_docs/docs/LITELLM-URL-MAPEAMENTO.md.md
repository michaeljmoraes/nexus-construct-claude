---
origem: C:/dev/ai-projects/nexus-construct/docs/LITELLM-URL-MAPEAMENTO.md
tipo: md
indexado_em: nexus_knowledge
---
# Mapeamento de URL do LiteLLM (containers)

Data: 2026-04-03

## Fonte única (canônica)

- Variável central: `NEXUS_LITELLM_URL`
- Definida em: `.env`
- Valor atual: `http://infra-litellm:4000`

## Matriz de migração (antes -> depois)

### Compose core

- `infra/docker-compose-core.yml`
  - `LITELLM_HOST=http://infra-litellm:4000` -> `LITELLM_HOST=${NEXUS_LITELLM_URL:-http://infra-litellm:4000}`
  - `LITELLM_URL=http://infra-litellm:4000` -> `LITELLM_URL=${NEXUS_LITELLM_URL:-http://infra-litellm:4000}`

- `infra/docker-compose.yml`
  - `LITELLM_HOST=http://infra-litellm:4000` -> `LITELLM_HOST=${NEXUS_LITELLM_URL:-http://infra-litellm:4000}`
  - `LITELLM_URL=http://infra-litellm:4000` -> `LITELLM_URL=${NEXUS_LITELLM_URL:-http://infra-litellm:4000}`

### Compose programs

- `infra/docker-compose-core-programs.yml`
  - `LITELLM_URL=http://infra-litellm:4000` -> `LITELLM_URL=${NEXUS_LITELLM_URL:-http://infra-litellm:4000}`

- `infra/docker-compose-system.yml` (legado)
  - `LITELLM_URL=http://nexus-litellm:4000` -> `LITELLM_URL=${NEXUS_LITELLM_URL:-http://infra-litellm:4000}`

### Deploy dinâmico (onboarding)

- `agents/cosmology/zelador/api.py`
  - Antes: injeção fixa `LITELLM_URL=http://litellm:4000`
  - Depois: injeção via `NEXUS_LITELLM_URL` (fallback `LITELLM_URL`, depois `http://litellm:4000`)

## Como trocar a URL agora

1. Alterar apenas `NEXUS_LITELLM_URL` no `.env`.
2. Rebuild dos stacks afetados:
   - `docker compose -f infra/docker-compose-core.yml up -d --build`
   - `docker compose -f infra/docker-compose-core-programs.yml up -d --build`
3. Validar health:
   - `curl http://localhost:4000/health/liveliness`
   - `curl http://localhost:9002/health`

## Observação

- O serviço LiteLLM continua definido em `infra/docker-compose-core-infra.yml` como `infra-litellm` com aliases de rede (`infra-litellm`, `litellm`, `nexus-litellm`) para compatibilidade.
