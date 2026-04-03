# 2026-04-03 — Padronização de portas, nomes e inventário atual

## Contexto
Foi consolidada a padronização canônica de portas, nomes de compose e nomes de containers. Também foi capturado o inventário runtime atual para evitar regressões futuras.

## Decisões oficiais
- Compose projects canônicos:
  - `nexus-core`
  - `nexus-core-system`
  - `nexus-world`
  - `nexus-onboarding`
- Containers runtime seguem o padrão `type-name` por stack.
- Portas canônicas por domínio foram fixadas e documentadas.
- Nomes legados `nexus-system` e `nexus-sistema` são históricos e não devem ser reintroduzidos.

## Inventário atual de containers
- `infra-qdrant`, `infra-redis`, `infra-db`, `infra-n8n`, `infra-litellm`, `infra-langfuse-db`, `infra-langfuse`, `infra-grafana`
- `founder-zelador`, `founder-arquiteto`, `founder-oraculo`, `founder-deus_ex_machina`
- `genysis-story`, `person-researcher`, `avatar-flynn`
- `program-accountant`, `program-chronicler`, `program-arbiter`, `program-translator`, `program-researcher`
- `visual-minecraft-server`, `visual-world-server`, `visual-dashboard`

## Lição persistida
Toda mudança de porta, nome ou stack deve ser refletida em:
1. `.claude/CLAUDE.md`
2. `.github/copilot-instructions.md`
3. `docs/PROMPT-ABERTURA.md`
4. `docs/ESTADO-TECNICO-ATUAL.md`
5. memórias Obsidian do Nexus

## Validação
- `docker compose -f infra/docker-compose-system.yml up -d --build` OK
- `docker compose -f infra/docker-compose-system.yml ps` OK
- Health checks `9001`, `9003`, `9004`, `9005`, `9006` retornaram 200
