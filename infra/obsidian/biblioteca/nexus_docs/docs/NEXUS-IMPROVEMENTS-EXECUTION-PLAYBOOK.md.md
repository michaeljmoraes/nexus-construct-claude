---
origem: C:/dev/ai-projects/nexus-construct/docs/NEXUS-IMPROVEMENTS-EXECUTION-PLAYBOOK.md
tipo: md
indexado_em: nexus_knowledge
---
# Nexus Improvements — Final Execution Playbook

Status: Approved for execution
Date: 2026-04-03
Primary executor: Flynn (on behalf of Delphus)
Related docs:
- docs/RFC-DISCO-E-NOMENCLATURA.md
- docs/FLYNN-EXECUTION-MATRIX.md
- docs/CONSOLIDACAO-DECISOES-E-PLANO-2026-04-03.md

---

## 1) Execution objective

Execute the Nexus improvements end-to-end with no environment break:

1. Canonical English naming model (`core/system/world`, `founder/person/program`).
2. Canonical metadata labels in all stacks.
3. Universal Disc contract for all agents.
4. Mandatory Disc + continuity capability (NA9 or NA9-lite) for Program agents.
5. Controlled container-name migration only after full validation.
6. DNA Lab materialization reliability (create + deploy + health) with persistent evidence.

---

## 2) Non-negotiable rules

- Keep production behavior stable during phases 1-4.
- Labels first, names later.
- Vault is source of truth for Disc.
- Qdrant stores Disc snapshots for indexing/audit.
- Flynn must emit evidence for every operation.
- Flynn must not execute banking-account operations.

---

## 3) Scope map (what will be touched)

## 3.1 Infrastructure files

- infra/docker-compose.yml
- infra/docker-compose-system.yml
- infra/docker-compose-world.yml

## 3.2 Program agents (mandatory Disc + continuity)

- agents/system/contador/api.py
- agents/system/cronista/api.py
- agents/system/arbitro/api.py
- agents/system/tradutor/api.py
- agents/system/pesquisador/api.py
- agents/system/*/disc.yaml (new)
- agents/system/*/na9_lite.py (new, if chosen implementation)

## 3.3 Shared contract/persistence helpers

- shared/disc/schema.py (new)
- shared/disc/io.py (new)
- shared/disc/indexer.py (new)

## 3.4 Validation and governance artifacts

- tests/unit/test_disc_schema.py (new)
- tests/unit/test_program_disc_presence.py (new)
- tests/unit/test_program_continuity_capability.py (new)
- docs/reports/phase-*.md (new execution evidence)

---

## 4) Phase-by-phase execution checklist

## Phase 1 — Governance and metadata labels (non-breaking)

Goal:
- Add canonical labels to all services and enforce `nexus.operator=delphus`.

Implementation checklist:
- Add labels in all compose services:
  - `nexus.kind`
  - `nexus.domain`
  - `nexus.agent_class` (agent services only)
  - `nexus.agent_name` (agent services only)
  - `nexus.operator=delphus`
- Do not rename `container_name` yet.

Validation:
- `docker compose -f infra/docker-compose.yml config`
- `docker compose -f infra/docker-compose-system.yml config`
- `docker compose -f infra/docker-compose-world.yml config`
- `docker compose -f infra/docker-compose.yml up -d`
- `docker compose -f infra/docker-compose-system.yml up -d`
- `docker compose -f infra/docker-compose-world.yml up -d`
- Verify health endpoints remain green.

Evidence required:
- Compose diff
- Service label listing
- Health-check output

Rollback:
- Revert compose patch and redeploy previous compose state.

---

## Phase 2 — Program Disc baseline (mandatory)

Goal:
- Every Program agent has canonical `disc.yaml` persisted in Vault path model.

Implementation checklist:
- Create minimal Disc files for each Program agent.
- Add Disc load path in Program APIs with compatibility fallback.
- Ensure canonical path logic: `/vault/agents/program/{name}/disc.yaml`.
- Keep old behavior if Disc not available (temporary fallback).

Validation:
- Program startup checks
- Disc read/write unit tests
- Endpoint behavior parity tests

Evidence required:
- List of created Disc files
- Program test output
- Runtime logs confirming Disc load

Rollback:
- Disable strict Disc enforcement, keep fallback mode active.

---

## Phase 3 — Program continuity capability (NA9 or NA9-lite)

Goal:
- Program agents expose continuity behavior equivalent to NA9.

Implementation checklist:
- Implement `na9_lite.py` for each Program (or shared module + adapter).
- Integrate continuity call in each Program request pipeline.
- Persist continuity state updates in Disc lifecycle.

Validation:
- Unit tests for recurrence detection and next-review signal.
- Integration smoke test per Program endpoint.

Evidence required:
- Continuity module diff
- Test suite output
- Sample continuity payload logs

Rollback:
- Feature-flag continuity logic and run without continuity module.

---

## Phase 4 — Disc indexing and audit in Qdrant

Goal:
- Index Disc snapshots with canonical payload and publish compliance report.

Implementation checklist:
- Create `nexus_discs` indexing flow.
- Emit payload:
  - `agent_name`
  - `agent_class`
  - `domain`
  - `schema_version`
  - `operator`
  - `updated_at`
  - `document_hash`
- Build compliance query/report scripts.

Validation:
- Qdrant collection exists and receives records.
- Query by class/domain/version returns expected coverage.

Evidence required:
- Indexing run output
- Coverage report
- Sample query results

Rollback:
- Stop index writer and restore previous non-indexed behavior.

---

## Phase 5 — Controlled container rename (optional, no-break)

Goal:
- Move to canonical container names only after full dependency validation.

Implementation checklist:
- Build dependency map of all consumers using container names.
- Execute staged rename by stack with compatibility window.
- Validate cross-stack communication and dashboards.

Validation:
- Full health matrix
- Mission roundtrip tests
- Dashboard and world-server checks

Evidence required:
- Before/after service mapping
- Validation report
- Rollback rehearsal result

Rollback:
- Revert names to previous known-good set and redeploy.

---

## Phase 6 — DNA Lab materialization and deployment reliability

Goal:
- Guarantee that newly generated agents are materially created on host and deployed as healthy containers.

Implementation checklist:
- Enforce Arquiteto generation in host-mounted path (`/app/agents` preferred, fallback `/agents`).
- Enforce Zelador dynamic path resolution for `agents` and `shared` inside containerized runtime.
- Normalize Docker image/container names to lowercase-safe format before `build/run`.
- Ensure generated agent baseline includes `dna.yaml`, `api.py`, `requirements.txt`, `Dockerfile`, `neuro/*`, and `cpf.py` when `api.py` imports `CPF`.
- Route DNA Lab mission fallback explicitly: `/criar-agente` then `/implantar-agente` when planning-only response is detected.

Validation:
- Verify artifacts present in workspace path `agents/{nome}/`.
- Verify Zelador logs show image build + container run completion.
- Verify `docker ps` shows new container `Up` with exposed port.
- Verify `GET /health` returns 200 for the new agent.

Evidence required:
- Arquiteto creation response payload.
- Workspace artifact listing.
- Zelador deployment logs.
- Runtime container status and health output.

Rollback:
- Remove failing container/image, regenerate artifacts, and redeploy via corrected path resolution.

---

## 5) Required execution evidence format

Every Flynn operation must produce:

- `operation_id`
- `phase`
- `action_type` (direct/delegated)
- `targets`
- `started_at`
- `finished_at`
- `status`
- `artifacts`
- `rollback_reference`

Store evidence in:
- docs/reports/phase-{n}-{timestamp}.md

---

## 6) Ready-to-run acceptance gates

A phase is accepted only if all gates pass:

1. Functional gate
2. Stability gate
3. Observability gate
4. Safety gate
5. Rollback gate

Global completion criteria:
- 100% agents have canonical Disc.
- 100% Program agents have continuity capability.
- 100% services have canonical labels and `nexus.operator=delphus`.
- Flynn can execute or orchestrate each phase with traceable evidence.
- DNA Lab generation only counts as complete when host artifacts + container up + health 200 are all satisfied.

---

## 7) Immediate next action (execution starts here)

Start with Phase 1:

1. Patch labels in all compose files.
2. Run compose config validation.
3. Redeploy stacks without renaming containers.
4. Capture evidence report.
5. Proceed to Phase 2 only after green health matrix.
