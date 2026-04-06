# Flynn Execution Matrix — Nexus Roadmap

Status: Active (validated)
Date: 2026-04-03
Scope: Operational execution model for Flynn
Operator: Delphus
Execution playbook: docs/NEXUS-IMPROVEMENTS-EXECUTION-PLAYBOOK.md
Consolidated decisions: docs/CONSOLIDACAO-DECISOES-E-PLANO-2026-04-03.md

## 0) Current execution snapshot (2026-04-03)

- Core agents rebuilt and running with current workspace code.
- System program agents rebuilt and running with current workspace code.
- Onboarding canonical file remains `infra/docker-compose-onboarding.yml`.
- Current onboarding runtime is intentionally empty (agents in 5000 range removed by operator).
- Canonical anti-regression labels remain mandatory for future onboarding creations:
	- `com.docker.compose.project=nexus-onboarding`
	- `com.docker.compose.service=<service_slug>`

---

## 1) Purpose

This matrix translates the RFC roadmap into Flynn-executable operations.
Every phase must be executable by Flynn directly or through delegation, with traceable evidence.

---

## 2) Global constraints

- Flynn may create and use tools to complete tasks.
- Flynn may use host execution when explicitly enabled.
- Flynn may orchestrate CLI workflows (including GitHub Copilot CLI) when needed.
- Flynn must keep all actions auditable.
- Flynn must return explicit no-op when an action is unavailable.
- Flynn is forbidden from banking-account operations and financial account transactions.

---

## 3) Execution matrix by phase

| Phase | Goal | Flynn Direct Actions | Flynn Delegation Actions | Endpoints/Tools | Required Evidence | Rollback Strategy |
|---|---|---|---|---|---|---|
| 1 — Governance and Identification | Add canonical labels and operator metadata | Generate compose patch, validate labels, run non-breaking checks | Ask Arquiteto for config generation support if needed | compose files, host exec, git workflow | Updated compose diff, container metadata listing, health checks | Revert compose patch, restart previous stack |
| 2 — Disc for Program Agents | Create Disc for program agents with canonical persistence | Create disc.yaml templates for program class, write canonical Vault path policy, add validation hooks | Delegate implementation details to Arquiteto; ask DEM for governance approval record | program APIs, shared schema module, Vault writer | Disc files for all programs, validation logs, read/write tests | Keep old behavior as fallback, disable strict validation temporarily |
| 3 — Universal Disc Coverage | Extend Disc to founders and person agents | Apply schema normalization, migrate paths, ensure compatibility loaders | Delegate per-agent adjustments to Arquiteto and class owners | founder/person APIs, shared loaders | Full agent coverage report, successful startup checks | Use compatibility reader and previous path fallback |
| 4 — Qdrant Indexing and Auditing | Index Disc snapshots and enable compliance queries | Create indexer flow, run indexing jobs, generate compliance report | Delegate specialized query/report generation to Pesquisador if needed | Qdrant client, audit scripts, reporting utilities | Indexed records by class/domain, audit report artifact | Pause indexer and restore previous index strategy |
| 5 — Container Renaming (Controlled) | Apply canonical container_name without breaking environment | Plan staged cutover, apply rename in controlled order, verify integrations | Coordinate with Zelador for runtime checks and restart sequence | docker compose, service discovery checks | Before/after service map, integration checks, full health matrix | Fast rollback to previous names and known-good compose |
| 6 — DNA Lab Materialization Reliability | Ensure new agents are truly materialized and deployed healthy | Validate host artifacts, verify required generated files, confirm health contract | Delegate `/criar-agente` to Arquiteto and `/implantar-agente` to Zelador in strict order | Arquiteto API, Zelador API, docker runtime checks | Creation payload, artifact listing, container `Up`, `/health` 200 | Regenerate artifacts, rebuild image, redeploy with corrected paths |

---

## 4) Flynn capability map

### 4.1 Native execution capabilities

- Host command execution (when enabled)
- Script creation and local automation
- Mission planning and action routing
- Delegation to founders and system programs
- Validation and health checks across stacks
- Git-based change management and deployment workflows

### 4.2 Delegation channels

- Arquiteto: code generation and structural agent changes
- Zelador: infrastructure operations and runtime stability
- Oraculo: purpose and trajectory validation
- DEM: governance decisions and system-program authority
- Program agents: specialized operational support

---

## 5) Evidence contract (mandatory)

Each Flynn-executed operation must emit evidence with:

- operation_id
- phase
- action_type (direct/delegated)
- target
- timestamp_start
- timestamp_end
- result_status
- artifacts
- rollback_reference

Minimum artifacts per phase:

- configuration diff
- command execution summary
- health-check outputs
- persistence validation output
- audit report (when applicable)

---

## 6) No-break policy

- Labels first, names later.
- Compatibility window is mandatory before strict mode.
- Every breaking-risk step requires validated rollback path.
- Service health and mission flow checks are gate conditions for phase completion.
- DNA Lab mission is incomplete if it returns only planning text without host artifacts and healthy runtime.

---

## 7) Phase completion gates

A phase is complete only if all gates pass:

1. Functional gate: expected behavior works.
2. Observability gate: evidence artifacts are present.
3. Stability gate: health endpoints remain green.
4. Safety gate: no forbidden operation class executed.
5. Rollback gate: rollback path validated.

---

## 8) Immediate execution backlog for Flynn

1. Build canonical mapping table: current services -> target class/domain/name.
2. Generate non-breaking labels patch for all compose files.
3. Draft program-agent Disc schema and validation checklist.
4. Produce migration dry-run report for phases 1 and 2.
5. Submit governance summary for Delphus approval.

---

## 9) Baseline matrix — person and program agents

### 9.1 Person-agent matrix (mandatory)

- Purpose disc persisted at startup with YAML auto-heal (`disc.yaml`).
- Local operational playbook loaded at startup (`playbook_local.yaml`).
- Mission receives explicit `missao_id`, classification and pipeline trace.
- Classification gate enforced before execution (`deterministica`, `cognitiva`, `ambigua`).
- Fast-path deterministic branch returns real result directly in `POST /missao`.
- Minimum telemetry contract in mission response:
	- `tempo_total_ms`
	- `tokens_info`
	- `tokens_breakdown`
	- `classificacao`
	- `workflow_candidates`
- Last execution audit endpoint available (`GET /ultima-execucao`).

### 9.2 Program-agent matrix (pertinent scope)

- Program Disc persisted in source and canonical Vault path.
- Continuity middleware tracks recurrence and review signals.
- Health and metrics endpoints stay mandatory (`/health`, `/metricas`).
- Disc contract is queryable for governance (`GET /disc`).
- Program runtime keeps compact logs and explicit operational scope.

### 9.3 Founder-agent matrix (mandatory)

- Founder mission endpoints must emit canonical mission envelope logs:
	- `INICIO DA MISSAO`
	- `[API-<Agente>] [REQ] ... missao_chars=<n>`
	- `[MISSION.TEXT] MISSAO_INTEGRAL_BEGIN/END`
	- `[API-<Agente>] [DONE] ...`
	- `FIM DA MISSAO`
- Founder mission response must keep minimum telemetry contract:
	- `tempo_total_ms`
	- `tokens_info`
	- `tokens_breakdown`
	- `classificacao`
	- `workflow_candidates`
- Founder runtime must preserve compact logs and explicit operational scope.

### 9.4 Canonical mission log contract (all classes)

- Applies to person, program and founder agents whenever a mission endpoint exists.
- Canonical API layer fields in `[REQ]`:
	- `api_id`
	- `classe`
	- `pipeline`
	- `prioridade`
	- `missao_chars`
- Canonical CPF layer fields in `[MISSAO]` and `[RESUMO]`:
	- `cpf_id`
	- `api_id`
	- `classe`
	- `pipeline`
	- `nas`
	- `ciclos`
	- `tokens`
	- `tempo_ms`
	- `missao`
