"""Helpers for mission/task correlation and Disc active work updates."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from .schema import ensure_disc_autonomy_extensions, validate_task_contract


def utc_now_iso() -> str:
    """Return UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).isoformat()


def build_task_context(
    *,
    mission_id: str,
    requested_by: str,
    owned_by: str,
    incoming_task_id: str | None = None,
    incoming_parent_task_id: str | None = None,
    incoming_root_task_id: str | None = None,
) -> dict[str, Any]:
    """Build a normalized task context from mission and optional incoming IDs."""
    task_id = (incoming_task_id or mission_id).strip()
    parent_task_id = incoming_parent_task_id.strip() if isinstance(incoming_parent_task_id, str) and incoming_parent_task_id.strip() else None
    root_task_id = (
        incoming_root_task_id.strip()
        if isinstance(incoming_root_task_id, str) and incoming_root_task_id.strip()
        else task_id
    )

    return {
        "task_id": task_id,
        "parent_task_id": parent_task_id,
        "root_task_id": root_task_id,
        "mission_id": mission_id,
        "requested_by": requested_by,
        "owned_by": owned_by,
    }


def build_task_record(
    *,
    task_context: dict[str, Any],
    title: str,
    description: str,
    status: str,
    priority: str = "media",
    current_role: str = "executor",
    acceptance_criteria: list[str] | None = None,
    evidence: list[dict[str, Any]] | None = None,
    summary: str = "",
    status_note: str = "",
    blocker_reason: str | None = None,
    next_action: str = "",
    required_skills: list[str] | None = None,
    provided_skills: list[str] | None = None,
    constraints: list[str] | None = None,
) -> dict[str, Any]:
    """Build and validate a canonical task record."""
    now = utc_now_iso()
    task = {
        "task_id": task_context["task_id"],
        "parent_task_id": task_context.get("parent_task_id"),
        "root_task_id": task_context["root_task_id"],
        "mission_id": task_context["mission_id"],
        "title": title,
        "description": description,
        "requested_by": task_context["requested_by"],
        "owned_by": task_context["owned_by"],
        "delegated_to": None,
        "status": status,
        "priority": priority,
        "current_role": current_role,
        "required_skills": required_skills or [],
        "provided_skills": provided_skills or [],
        "constraints": constraints or [],
        "acceptance_criteria": acceptance_criteria or ["processar missão com resposta auditável"],
        "evidence": evidence or [],
        "feedback_to_requester": {
            "summary": summary or "execução registrada",
            "status_note": status_note or status,
            "blocker_reason": blocker_reason,
            "impact": None,
            "proposal": None,
        },
        "blocker_reason": blocker_reason,
        "next_action": next_action or "aguardar próximo estado",
        "due_at": None,
        "created_at": now,
        "updated_at": now,
    }
    validate_task_contract(task)
    return task


def apply_task_to_disc(
    disc: dict[str, Any],
    *,
    task_context: dict[str, Any],
    role: str,
    status: str,
    blockers: list[str] | None = None,
    next_checkpoint: str = "mission_update",
    default_report_to: str = "delphus",
    default_max_parallel_tasks: int = 3,
    default_escalation_targets: list[str] | None = None,
) -> dict[str, Any]:
    """Update Disc autonomy extension blocks with current task context."""
    normalized = ensure_disc_autonomy_extensions(
        disc,
        default_report_to=default_report_to,
        default_role=role,
        default_max_parallel_tasks=default_max_parallel_tasks,
        default_escalation_targets=default_escalation_targets or [],
    )

    normalized["active_work"].update(
        {
            "root_task_id": task_context.get("root_task_id"),
            "current_task_id": task_context.get("task_id"),
            "current_role": role,
            "current_status": status,
            "current_blockers": blockers or [],
            "next_checkpoint": next_checkpoint,
        }
    )
    return normalized
