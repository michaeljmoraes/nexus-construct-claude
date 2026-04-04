---
origem: C:/dev/ai-projects/nexus-construct/docs/RFC-DISCO-E-NOMENCLATURA.md
tipo: md
indexado_em: nexus_knowledge
---
# RFC — Nexus Universal Disc and Canonical Naming

Status: Proposed (updated after SVG roadmap analysis)
Date: 2026-04-03
Scope: Conceptual architecture + rollout plan
Official operator: Delphus

---

## 1) Context and motivation

Nexus is a civilization of agents, not only a set of APIs. To preserve identity, continuity, and governance:

- every agent must have a Disc (TRON analogy: identity and purpose core)
- agent taxonomy must be explicit and queryable at runtime
- container naming and metadata must reflect civilizational roles
- Disc persistence must use existing persistence layers (Vault and Qdrant)

This RFC defines the canonical contract before implementation changes.

---

## 2) Goals

1. Define official entity taxonomy for Nexus.
2. Standardize container naming and operational labels.
3. Define a universal Disc contract for all agent classes.
4. Define Disc persistence with canonical source + semantic index.
5. Define phased rollout with no environment break.

### 2.1 Execution ownership principle

All improvements defined in this RFC are intended to become executable capabilities of Flynn.
Flynn is the primary execution agent for Nexus construction work, under explicit governance and safety constraints.

---

## 3) Canonical taxonomy (Matrix analogy)

### 3.1 Agent classes

- founder: founder agents (e.g., zelador, arquiteto, oraculo, deus_ex_machina)
- person: person agents (e.g., genysis-story, flynn, researcher)
- program: system program agents (e.g., contador, cronista, arbitro, tradutor, pesquisador)

### 3.2 Non-agent classes

- infra: infrastructure services (qdrant, redis, litellm, langfuse, postgres, n8n)
- visual: world visualization services (minecraft, world-server, dashboard)

### 3.3 Operational domains

- core: founders + persons + core infrastructure
- system: program agents
- world: visual world stack
- onboarding: test person agents lifecycle before world graduation

### 3.4 Domain boundary rule

- `core` is the civilizational kernel (founders + core persons + core infra).
- `system` is operational support (program agents only).
- `world` is visualization/runtime interface (minecraft + world services).
- `onboarding` is transient validation lifecycle for test persons before graduation.
- New domains (`biblioteca`, `pentest`, `vila-*`) must start isolated in dedicated compose stacks and only consume shared contracts from `core`.

---

## 4) Docker naming standard (English only)

### 4.1 Canonical container name

type-name inside each runtime stack.

Current runtime patterns:

- core stack: founder-*, person-*, infra-*
- system stack: program-*
- world stack: visual-*

Target examples:

- founder-arquiteto
- founder-oraculo
- avatar-flynn
- program-accountant
- infra-qdrant
- visual-dashboard

Compatibility policy:

- Compose project names use nexus-core-infra, nexus-core, nexus-core-programs, nexus-world and nexus-onboarding
- labels carry canonical identity and operator metadata
- legacy nexus-* container names are historical references only

### 4.4 Compose portfolio (canonical and planned)

Canonical in operation:

- `infra/docker-compose-core-infra.yml` → project `nexus-core-infra`
- `infra/docker-compose-core.yml` → project `nexus-core`
- `infra/docker-compose-core-programs.yml` → project `nexus-core-programs`
- `infra/docker-compose-world.yml` → project `nexus-world`
- `infra/docker-compose-onboarding.yml` → project `nexus-onboarding`

Planned expansion (after validation gates):

- `infra/docker-compose-biblioteca.yml` → project `nexus-biblioteca`
- `infra/docker-compose-pentest.yml` → project `nexus-pentest`
- `infra/docker-compose-vila-<slug>.yml` → project `nexus-vila-<slug>`

Activation policy:

- `infra`, `core`, `programs`, `world` are baseline stacks (started in order: infra → core → programs → world).
- `onboarding` is ephemeral and may remain empty (`services: {}`) outside validation windows.
- `biblioteca`, `pentest`, and each `vila-*` are demand-driven and must not be auto-started globally.

### 4.3 Onboarding compose canonical file

- Canonical onboarding compose file: `infra/docker-compose-onboarding.yml`
- Legacy file `infra/docker-compose-nexus-onboarding.yml` is deprecated/removed and must not be recreated.
- Mandatory runtime labels for onboarding containers created by Zelador:
  - `com.docker.compose.project=nexus-onboarding`
  - `com.docker.compose.service=<service_slug>`
- Canonical onboarding container naming:
  - `person-agenteteste*`

### 4.2 Required labels

- nexus.kind = agent | infra | visual
- nexus.domain = core | system | world
- nexus.agent_class = founder | person | program (only when kind=agent)
- nexus.agent_name = agent slug
- nexus.operator = delphus
- nexus.disc.version = disc schema version

Benefit: robust identification without relying on container name parsing.

---

## 5) Universal Disc contract

Every agent has a Disc. The Disc is the identity + purpose + continuity contract.

### 5.1 Base fields (all agents)

- schema_version
- agent:
  - name
  - class (founder/person/program)
  - domain (core/system)
- identity:
  - archetype
  - role
  - operational_signature
- purpose:
  - base
  - current_focus
  - limits
- governance:
  - official_operator: delphus
  - active_policies
- capabilities:
  - accepted_inputs
  - expected_outputs
  - allowed_actions
  - forbidden_actions
- continuity:
  - state
  - recurrences
  - next_review
- observability:
  - last_cycle
  - health
  - alerts

### 5.2 Class extensions

#### founder

- civilization_mandate
- jurisdiction
- decision_protocols
- strategic_dependencies

#### person

- cognitive_style
- operational_preferences
- evolution_track

#### program

- service_contract (input/output)
- operational_sla
- fallback_mode
- operational_limits

---

## 6) Disc persistence

### 6.1 Canonical source of truth

Obsidian Vault (persistent volume: nexus-obsidian-vault):

- canonical path: /vault/agents/{class}/{name}/disc.yaml

Rationale:

- human-readable
- aligned with civilizational memory model
- already present in the current architecture

### 6.2 Semantic index

Qdrant:

- suggested collection: nexus_discs
- minimum payload:
  - agent_name
  - agent_class
  - domain
  - schema_version
  - operator
  - updated_at
  - document_hash

Rationale:

- semantic lookup and filtering by class/domain
- continuity and compliance auditing at scale

### 6.3 Local cache (optional)

- local in-container file is allowed for performance
- local file is never the source of truth
- canonical write flow: Vault first, Qdrant index second

---

## 7) Disc read/write policy

Read order at runtime:

1. Vault (canonical)
2. local cache fallback (contingency only)

Write order:

1. validate schema
2. persist to Vault
3. index snapshot in Qdrant
4. update runtime state

Consistency rule:

- when Vault and snapshot diverge, Vault wins
- divergence is logged as operational alert

---

## 8) NA9 and Disc decision for Program agents

### 8.1 Disc requirement

- Program agents must have Disc: mandatory.

### 8.2 NA9 requirement

- Program agents should also have continuity logic equivalent to NA9.
- For FastAPI-direct programs, this can start as NA9-lite (no full LangGraph required):
  - purpose reinforcement
  - recurrence detection
  - next-review signal

Policy:

- continuity capability is mandatory
- implementation form (full NA9 node vs NA9-lite module) is class-dependent

---

## 9) Flynn operational mandate (Delphus representation)

Intent:

- Flynn acts as Delphus' operational representative to build Nexus end-to-end.

Allowed scope:

- create new tools
- use existing tools
- execute host operations when explicitly enabled
- orchestrate external CLIs when needed (including GitHub Copilot CLI)
- delegate to founders/programs and coordinate autonomous execution

Forbidden scope:

- no banking-account operations
- no financial account transactions or direct banking actions

Governance constraints:

- all actions must be auditable
- no hidden side effects
- explicit no-op when action is unavailable
- all roadmap phases in this RFC are Flynn-executable capabilities (directly or via delegation)

---

## 10) Phased rollout (no-break)

### Phase 1 — Governance and identification

- add canonical labels to all services
- enforce official operator = delphus
- keep legacy aliases only as historical references

Expected result:

- class/domain filtering works without container renaming

### Phase 2 — Disc for Program agents

- create minimal disc.yaml for contador, cronista, arbitro, tradutor, pesquisador
- persist canonical Disc to Vault for all programs
- preserve existing API behavior (no breaking change)

Expected result:

- 100% of program agents with canonical Disc in Vault

### Phase 3 — Universal Disc coverage

- unify Disc structure for founders and persons
- normalize canonical paths by class/name

Expected result:

- 100% of agents with canonical Disc schema

### Phase 4 — Qdrant indexing and auditing

- index Disc snapshots in Qdrant
- enable queries by class/domain/version
- publish compliance and continuity reports

Expected result:

- full Disc traceability in Vault + Qdrant

### Phase 5 — container_name renaming (optional, controlled)

- execute only after external dependency validation
- maintain compatibility window and migration documentation
- perform staged cutover with rollback path

Expected result:

- naming standard applied without operational break

---

## 10.1) Port allocation policy (canonical)

The following ranges are reserved to avoid overlap and to preserve domain identity:

- `8000-8099`: core persons and adjacent domain-facing APIs (`person-*`)
- `8100-8199`: founders (`founder-*`)
- `8200-8299`: world services (`visual-*`)
- `9000-9099`: system programs (`program-*`) and infra guardians
- `5000-5999`: onboarding test agents only (`person-agenteteste*`)

Fixed shared infra ports remain canonical where already established:

- `3000` (Langfuse), `3001` (Grafana), `4000` (LiteLLM), `5432` (Postgres), `5678` (n8n), `6333/6334` (Qdrant), `6379` (Redis), `25565` (Minecraft).

Rules:

- no service may bind outside its reserved domain range without explicit RFC update
- onboarding ports are recyclable and never treated as persistent production identities
- world-facing additions for new domains must route through dedicated compose stacks and explicit labels

---

## 11) Compatibility risks and mitigations

Main risks:

- premature container_name renaming breaks integrations
- divergence between local and canonical Disc
- partial rollout creates long-lived heterogeneity

Mitigations:

- labels first, names later
- explicit precedence rule (Vault wins)
- schema validation at startup and write path
- phased coverage metrics

---

## 12) Acceptance criteria

1. All agents have valid Disc under the canonical schema.
2. All Discs are persisted in Vault at canonical class/name paths.
3. Disc snapshots are indexed in Qdrant with minimum metadata.
4. All services expose canonical labels including nexus.operator=delphus.
5. Operational queries by class/domain return 100% coverage.
6. Program agents expose continuity capability (NA9 full or NA9-lite).
7. Flynn can execute or orchestrate every rollout phase defined in this RFC with traceable actions.

---

## 13) Naming and identity decisions

- Official operator name: Delphus
- Demiurgo: legacy/historical alias only
- Compose projects: nexus-core-infra, nexus-core, nexus-core-programs, nexus-world, nexus-onboarding
- Runtime containers: type-name pattern without nexus- prefix
- legacy names for system and world are retired; canonical standards use system and world
- Onboarding canonical file: `infra/docker-compose-onboarding.yml`
- `infra/docker-compose-nexus-onboarding.yml` is legacy and must not be recreated

---

## 14) Next step (still no implementation)

Prepare execution design package:

1. formal disc.yaml schema (base + class extensions)
2. mapping matrix agent -> class/domain
3. compose-level migration checklist
4. phase-by-phase operational validation plan
5. rollback plan for Phase 5 renaming
6. port-range compliance validator for compose files and Zelador deployment path

Reference execution artifact:

- Flynn phase execution matrix: docs/FLYNN-EXECUTION-MATRIX.md
- Final execution playbook: docs/NEXUS-IMPROVEMENTS-EXECUTION-PLAYBOOK.md

---

## 15) Runtime validation snapshot (2026-04-03)

The canonical naming and port policy is now reflected in the active runtime.

Observed containers by stack:

- Core/infra: `infra-qdrant`, `infra-redis`, `infra-db`, `infra-n8n`, `infra-litellm`, `infra-langfuse-db`, `infra-langfuse`, `infra-grafana`
- Founders/persons: `founder-zelador`, `founder-arquiteto`, `founder-oraculo`, `founder-deus_ex_machina`, `genysis-story`, `person-researcher`, `avatar-flynn`
- System: `program-accountant`, `program-chronicler`, `program-arbiter`, `program-translator`, `program-researcher`
- World: `visual-minecraft-server`, `visual-world-server`, `visual-dashboard`

Validation note:

- `nexus-system` and `nexus-sistema` are historical aliases only and must not be reintroduced in compose, docs, or runtime labels.
- Any future port or name change must update the canonical docs and the Obsidian memory trail in the same change set.
- SVG analysis baseline: docs/reports/nexus_implementation_detailed-analysis.md
