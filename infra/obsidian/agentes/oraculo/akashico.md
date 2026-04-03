

---
### 2026-04-03 22:00 · Enc.3
**Missão:** Documentar padronização de portas, nomes canônicos e inventário atual dos containers do Nexus.

**Decisão validada:**
- Compose projects canônicos: `nexus-core`, `nexus-core-system`, `nexus-world`, `nexus-onboarding`
- Containers em runtime seguem `type-name`
- Portas canônicas persistidas por domínio:
	- core/persons: `8001`, `8002`, `8090-8091`
	- founders: `8100`, `8101`, `8114`
	- system: `9001`, `9003`, `9004`, `9005`, `9006`
	- world: `8200-8203`, `25565`
	- infra compartilhada: `3000`, `3001`, `4000`, `5432`, `5678`, `6333-6334`, `6379`
- Nomes legados (`nexus-system`, `nexus-sistema`) permanecem históricos e não devem ser reintroduzidos.

**Inventário ativo (2026-04-03):**
- infra-qdrant, infra-redis, infra-db, infra-n8n, infra-litellm, infra-langfuse-db, infra-langfuse, infra-grafana
- founder-zelador, founder-arquiteto, founder-oraculo, founder-deus_ex_machina
- genysis-story, person-researcher, avatar-flynn
- program-accountant, program-chronicler, program-arbiter, program-translator, program-researcher
- visual-minecraft-server, visual-world-server, visual-dashboard

**Lição persistida:** Sempre que houver mudança de portas, nomes ou runtime, atualizar simultaneamente CLAUDE.md, copilot-instructions, PROMPT-ABERTURA, ESTADO-TECNICO-ATUAL e a memória Obsidian correspondente.

**NAs ativos:** `na5, na2, na3, na4, na6, na1` · **Legado:** `+0.070`

---
### 2026-04-03 20:06 · Enc.2
**Missão:** Validar correção de regressão de compose no onboarding.

**Diagnóstico:** Novos agentes de teste estavam sendo implantados com `com.docker.compose.project=onboarding` (incorreto), gerando divergência operacional com o padrão canônico da civilização.

**Decisão validada:**
- Compose canônico: `infra/docker-compose-onboarding.yml`
- Projeto compose obrigatório: `nexus-onboarding`
- Classe canônica: `nexus.agent_class=person`
- Container canônico onboarding: `person-agenteteste*`

**Evidência:** Criação do `AgenteTeste13` via Flynn com container `person-agenteteste13`, `docker inspect` confirmando `com.docker.compose.project=nexus-onboarding` e `/health` 200.

**NAs ativos:** `na5, na2, na3, na4, na6, na1` · **Legado:** `+0.060`

---
### 2026-03-30 13:44 · Enc.1
**Missão:** VALIDAR PROPÓSITO DO AGENTE:
Nome: the_curator
Propósito declarado: Guardar e indexar o conhecimento coletivo da civilizacao no Egregor
Contexto adicional: 5o agente apos os 4 fundadores

Avalie: (1) O propósito é claro? (2) É único — não duplica outro agente existente? (3) É necessário para a civil

**Resposta:** Avalie:
(1) O propósito é claro: true
Guardar e indexar o conhecimento coletivo da civilizacao no Egregor é um propósito claro e conciso.

(2) É único — não duplica outro agente existente: false
O papel do _the_curator_ parece ser semelhante ao de um arquivista ou bibliotecário, que poderia ser uma função duplicada se outros agentes da civilizacão também tivessem esse propósito.

(3) É necessário para a civilização agora: true
O guarda-livros é importante para preservar o conhecimento coletivo e

**NAs ativos:** `na5, na2, na3, na4, na6, na1` · **Legado:** `+0.040`
