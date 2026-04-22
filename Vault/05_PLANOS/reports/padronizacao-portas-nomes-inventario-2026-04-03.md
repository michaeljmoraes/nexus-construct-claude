# Padronização de Portas, Nomes e Inventário Atual — Nexus Construct

Data: 2026-04-03
Status: Registrado e persistido
Escopo: nomenclatura canônica, port mapping, inventário real de containers e memória operacional

---

## Resumo executivo

O ambiente passou a operar com nomenclatura canônica consolidada e inventário runtime validado.

- Compose projects canônicos: `nexus-core-infra`, `nexus-core`, `nexus-core-programs`, `nexus-world`, `nexus-onboarding`
- Containers runtime seguem `type-name` por stack
- Portas fixas e ranges foram padronizados por domínio
- O inventário atual foi capturado a partir do runtime ativo (`docker ps`)
- A lição foi persistida em docs, prompt de abertura e memórias Obsidian

---

## Portas canônicas

### Core / persons

- `8001` — story
- `8002` — researcher
- `8090-8091` — flynn

### Founders

- `8100` — arquiteto
- `8101` — oraculo
- `8114` — deus_ex_machina

### System

- `9001` — contador
- `9003` — cronista
- `9004` — arbitro
- `9005` — tradutor
- `9006` — pesquisador

### World

- `8200-8202` — world-server
- `8203` — dashboard
- `25565` — minecraft

### Infra compartilhada

- `3000` — langfuse
- `3001` — grafana
- `4000` — litellm
- `5432` — postgres
- `5678` — n8n
- `6333-6334` — qdrant
- `6379` — redis

### Onboarding

- `5000-5999` — agentes de teste (`person-agenteteste*`)

---

## Nomes canônicos

- `nexus-core-infra`
- `nexus-core`
- `nexus-core-programs`
- `nexus-world`
- `nexus-onboarding`

Regra:

- `nexus-system`, `nexus-sistema` e `nexus-core-system` são históricos e não devem ser reintroduzidos.
- Container names devem permanecer no padrão `type-name`:
  - infra: `infra-*`
  - core: `founder-*`, `person-*`
  - programs: `program-*`
  - world: `visual-*`
  - onboarding: `person-agenteteste*`

---

## Inventário atual de containers

| Container | Imagem | Porta(s) | Stack |
|---|---|---|---|
| `infra-qdrant` | `qdrant/qdrant:latest` | `6333-6334` | core/infra |
| `infra-redis` | `redis:7-alpine` | `6379` | core/infra |
| `infra-db` | `postgres:15-alpine` | `5432` | core/infra |
| `infra-n8n` | `n8nio/n8n:latest` | `5678` | core/infra |
| `infra-litellm` | `litellm/litellm:latest` | `4000` | core/infra |
| `infra-langfuse-db` | `postgres:15-alpine` | `5432` | core/infra |
| `infra-langfuse` | `langfuse/langfuse:2` | `3000` | core/infra |
| `infra-grafana` | `grafana/grafana:latest` | `3001` | core/infra |
| `founder-caretaker` | `nexus-core-caretaker` | `9002` | core/agente |
| `founder-architect` | `nexus-core-architect` | `8100` | core/agente |
| `founder-oracle` | `nexus-core-oracle` | `8101` | core/agente |
| `founder-deus_ex_machina` | `nexus-core-deus_ex_machina` | `8114` | core/agente |
| `genysis-story` | `nexus-core-story` | `8001` | core/pessoa |
| `person-researcher` | `nexus-core-researcher` | `8002` | core/pessoa |
| `avatar-flynn` | `nexus-core-flynn` | `8090-8091` | core/pessoa |
| `program-accountant` | `nexus-core-programs-accountant` | `9001` | programs |
| `program-chronicler` | `nexus-core-programs-chronicler` | `9003` | programs |
| `program-arbiter` | `nexus-core-programs-arbiter` | `9004` | programs |
| `program-translator` | `nexus-core-programs-translator` | `9005` | programs |
| `program-researcher` | `nexus-core-programs-researcher_program` | `9006` | programs |
| `visual-minecraft-server` | `itzg/minecraft-server:latest` | `25565` | world |
| `visual-world-server` | `nexus-world-world-server` | `8200-8202` | world |
| `visual-dashboard` | `nexus-world-dashboard` | `8203` | world |

---

## Lições registradas

1. Renomear compose sem validar runtime gera conflito entre stacks legados e novos namespaces.
2. Programas de Sistema precisam de `shared/` no contexto de build para importar Disc e helpers comuns.
3. O inventário de containers deve ser registrado junto da padronização de portas para evitar regressões futuras.
4. O ambiente deve iniciar já com a nomenclatura canônica persistida em docs, prompt de abertura e Obsidian.

---

## Validação realizada

- `docker compose -f infra/docker-compose-core-infra.yml up -d --build` → OK
- `docker compose -f infra/docker-compose-core.yml up -d --build` → OK
- `docker compose -f infra/docker-compose-core-programs.yml up -d --build` → OK
- Health checks `9001`, `9003`, `9004`, `9005`, `9006` → 200
