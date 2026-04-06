"""Canonical Disc schema helpers for Nexus."""

from __future__ import annotations

from typing import Any


DISC_SCHEMA_VERSION = "1.0"

TASK_STATUSES = {"pending", "in_progress", "blocked", "completed", "failed", "canceled"}
TASK_PRIORITIES = {"baixa", "media", "alta", "critica"}
TASK_ROLES = {"leader", "executor", "reviewer"}

SKILL_CATEGORIES = {"coding", "infra", "governance", "memory", "observability", "world", "onboarding"}
SKILL_SAFETY_CLASSES = {"low_risk", "medium_risk", "high_risk"}
SKILL_STATUSES = {"draft", "testing", "validated", "deprecated", "revoked"}
AGENT_CLASSES = {"founder", "person", "program"}


def _require_non_empty_str(data: dict[str, Any], field: str) -> str:
    value = data.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Campo obrigatório inválido: {field}")
    return value.strip()


def _require_list(data: dict[str, Any], field: str) -> list[Any]:
    value = data.get(field)
    if not isinstance(value, list):
        raise ValueError(f"Campo obrigatório inválido: {field}")
    return value


def _validate_agent_classes(values: list[Any], field: str) -> None:
    for item in values:
        if item not in AGENT_CLASSES:
            raise ValueError(f"Campo inválido: {field} contém classe não suportada: {item}")


def validate_task_contract(task: dict[str, Any]) -> None:
    """Validate canonical task contract used for delegation and feedback."""
    required = [
        "task_id",
        "root_task_id",
        "mission_id",
        "title",
        "description",
        "requested_by",
        "owned_by",
        "status",
        "priority",
        "acceptance_criteria",
        "evidence",
        "feedback_to_requester",
        "next_action",
        "created_at",
        "updated_at",
    ]
    for field in required:
        if field not in task:
            raise ValueError(f"Task incompleta: faltando {field}")

    for field in ["task_id", "root_task_id", "mission_id", "title", "description", "requested_by", "owned_by", "next_action", "created_at", "updated_at"]:
        _require_non_empty_str(task, field)

    status = _require_non_empty_str(task, "status")
    if status not in TASK_STATUSES:
        raise ValueError(f"Task inválida: status não suportado ({status})")

    priority = _require_non_empty_str(task, "priority")
    if priority not in TASK_PRIORITIES:
        raise ValueError(f"Task inválida: prioridade não suportada ({priority})")

    current_role = task.get("current_role")
    if current_role is not None and current_role not in TASK_ROLES:
        raise ValueError(f"Task inválida: current_role não suportado ({current_role})")

    acceptance_criteria = _require_list(task, "acceptance_criteria")
    if not acceptance_criteria:
        raise ValueError("Task inválida: acceptance_criteria vazio")
    if not all(isinstance(item, str) and item.strip() for item in acceptance_criteria):
        raise ValueError("Task inválida: acceptance_criteria deve conter strings não vazias")

    evidence = _require_list(task, "evidence")
    for item in evidence:
        if not isinstance(item, dict):
            raise ValueError("Task inválida: evidence deve conter objetos")
        if not isinstance(item.get("type"), str) or not item.get("type"):
            raise ValueError("Task inválida: evidence.type é obrigatório")
        if not isinstance(item.get("reference"), str) or not item.get("reference"):
            raise ValueError("Task inválida: evidence.reference é obrigatório")

    feedback = task.get("feedback_to_requester")
    if not isinstance(feedback, dict):
        raise ValueError("Task inválida: feedback_to_requester deve ser objeto")
    _require_non_empty_str(feedback, "summary")
    _require_non_empty_str(feedback, "status_note")

    if status == "blocked":
        blocker_reason = task.get("blocker_reason")
        if not isinstance(blocker_reason, str) or not blocker_reason.strip():
            raise ValueError("Task inválida: blocker_reason obrigatório quando status=blocked")


def validate_skill_contract(skill: dict[str, Any]) -> None:
    """Validate canonical skill contract used for assignment and governance."""
    required = [
        "skill_id",
        "name",
        "version",
        "summary",
        "owner_agent",
        "category",
        "input_contract",
        "output_contract",
        "safety_class",
        "allowed_for_classes",
        "dependencies",
        "tests_required",
        "validation_protocol",
        "rollout_policy",
        "rollback_policy",
        "status",
        "validated_by",
    ]
    for field in required:
        if field not in skill:
            raise ValueError(f"Skill incompleta: faltando {field}")

    skill_id = _require_non_empty_str(skill, "skill_id")
    if not skill_id.startswith("skill."):
        raise ValueError("Skill inválida: skill_id deve iniciar com 'skill.'")

    for field in ["name", "version", "summary", "owner_agent", "rollout_policy", "status"]:
        _require_non_empty_str(skill, field)

    category = _require_non_empty_str(skill, "category")
    if category not in SKILL_CATEGORIES:
        raise ValueError(f"Skill inválida: category não suportada ({category})")

    safety_class = _require_non_empty_str(skill, "safety_class")
    if safety_class not in SKILL_SAFETY_CLASSES:
        raise ValueError(f"Skill inválida: safety_class não suportada ({safety_class})")

    status = _require_non_empty_str(skill, "status")
    if status not in SKILL_STATUSES:
        raise ValueError(f"Skill inválida: status não suportado ({status})")

    if skill.get("rollout_policy") not in {"canary", "staged", "full"}:
        raise ValueError("Skill inválida: rollout_policy deve ser canary, staged ou full")

    allowed_for_classes = _require_list(skill, "allowed_for_classes")
    if not allowed_for_classes:
        raise ValueError("Skill inválida: allowed_for_classes vazio")
    _validate_agent_classes(allowed_for_classes, "allowed_for_classes")

    forbidden_for_classes = skill.get("forbidden_for_classes", [])
    if not isinstance(forbidden_for_classes, list):
        raise ValueError("Skill inválida: forbidden_for_classes deve ser lista")
    _validate_agent_classes(forbidden_for_classes, "forbidden_for_classes")

    for field in ["dependencies", "tests_required", "validation_protocol", "rollback_policy", "validated_by"]:
        values = _require_list(skill, field)
        if field in {"tests_required", "validation_protocol", "rollback_policy"} and not values:
            raise ValueError(f"Skill inválida: {field} não pode ser vazio")

    if status == "validated":
        validated_at = skill.get("validated_at")
        if not isinstance(validated_at, str) or not validated_at.strip():
            raise ValueError("Skill inválida: validated_at obrigatório quando status=validated")


def ensure_disc_autonomy_extensions(
    disc: dict[str, Any],
    *,
    default_report_to: str = "delphus",
    default_role: str = "executor",
    default_max_parallel_tasks: int = 3,
    default_escalation_targets: list[str] | None = None,
) -> dict[str, Any]:
    """Ensure autonomy extension blocks exist without breaking current Disc schema."""
    normalized = dict(disc)

    active_work = dict(normalized.get("active_work", {}))
    active_work.setdefault("root_task_id", None)
    active_work.setdefault("current_task_id", None)
    active_work.setdefault("current_role", default_role)
    active_work.setdefault("current_status", "idle")
    active_work.setdefault("current_blockers", [])
    active_work.setdefault("next_checkpoint", "startup")
    normalized["active_work"] = active_work

    delegation_profile = dict(normalized.get("delegation_profile", {}))
    delegation_profile.setdefault("can_lead", True)
    delegation_profile.setdefault("can_be_led", True)
    delegation_profile.setdefault("max_parallel_tasks", default_max_parallel_tasks)
    delegation_profile.setdefault("escalation_targets", default_escalation_targets or [])
    normalized["delegation_profile"] = delegation_profile

    skills_profile = dict(normalized.get("skills_profile", {}))
    skills_profile.setdefault("assigned_skills", [])
    skills_profile.setdefault("preferred_skills", [])
    skills_profile.setdefault("restricted_skills", [])
    skills_profile.setdefault("last_skill_validation", None)
    normalized["skills_profile"] = skills_profile

    feedback_channel = dict(normalized.get("feedback_channel", {}))
    feedback_channel.setdefault("default_report_to", default_report_to)
    feedback_channel.setdefault("report_frequency", "on_state_change")
    feedback_channel.setdefault("report_contract_version", "1.0")
    normalized["feedback_channel"] = feedback_channel

    return normalized


def build_program_disc(
    *,
    name: str,
    porta: int,
    proposito: str,
    modelo: str,
    governado_por: str,
    descricao: str,
) -> dict[str, Any]:
    """Build a minimal canonical Disc for a system program agent."""
    return {
        "schema_version": DISC_SCHEMA_VERSION,
        "agent": {
            "name": name,
            "class": "program",
            "domain": "system",
        },
        "identity": {
            "archetype": descricao,
            "role": descricao,
            "operational_signature": f"program-{name}:{porta}",
        },
        "purpose": {
            "base": proposito,
            "current_focus": proposito,
            "limits": [
                "no banking-account operations",
                "no hidden side effects",
                "respect explicit API contract",
            ],
        },
        "governance": {
            "official_operator": "delphus",
            "governed_by": governado_por,
            "active_policies": [
                "labels-first",
                "vault-first",
                "no hidden side effects",
            ],
        },
        "capabilities": {
            "accepted_inputs": ["http-json"],
            "expected_outputs": ["json"],
            "allowed_actions": ["health", "metricas"],
            "forbidden_actions": [
                "banking",
                "financial transactions",
                "filesystem outside vault",
            ],
        },
        "continuity": {
            "state": "active",
            "recurrences": 0,
            "next_review": "startup",
        },
        "observability": {
            "last_cycle": None,
            "health": "unknown",
            "alerts": [],
        },
        "runtime": {
            "name": name,
            "type": "programa_sistema",
            "port": porta,
            "model": modelo,
            "restart": "always",
        },
    }


def validate_program_disc(disc: dict[str, Any]) -> None:
    """Validate the minimum Disc contract for a system program."""
    required_top_level = {
        "schema_version",
        "agent",
        "identity",
        "purpose",
        "governance",
        "capabilities",
        "continuity",
        "observability",
        "runtime",
    }
    missing = sorted(required_top_level.difference(disc))
    if missing:
        raise ValueError(f"Disc incompleto: faltando {', '.join(missing)}")

    agent = disc["agent"]
    if agent.get("class") != "program":
        raise ValueError("Disc inválido: agent.class deve ser 'program'")
    if agent.get("domain") != "system":
        raise ValueError("Disc inválido: agent.domain deve ser 'system'")

    governance = disc["governance"]
    if governance.get("official_operator") != "delphus":
        raise ValueError("Disc inválido: governance.official_operator deve ser 'delphus'")

    runtime = disc["runtime"]
    if runtime.get("restart") != "always":
        raise ValueError("Disc inválido: runtime.restart deve ser 'always'")
