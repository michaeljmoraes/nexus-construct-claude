"""Unit tests for task/skill contracts and Disc autonomy extension."""

from __future__ import annotations

import unittest

from shared.disc import ensure_disc_autonomy_extensions, validate_skill_contract, validate_task_contract


class DiscTaskSkillContractsTest(unittest.TestCase):
    """Validate canonical contracts introduced for autonomy planning."""

    def test_validate_task_contract_accepts_minimal_valid_payload(self) -> None:
        task = {
            "task_id": "task-001",
            "root_task_id": "task-001",
            "mission_id": "M-001",
            "title": "Criar checklist",
            "description": "Criar checklist de validacao",
            "requested_by": "flynn",
            "owned_by": "arquiteto",
            "status": "in_progress",
            "priority": "alta",
            "acceptance_criteria": ["arquivo criado"],
            "evidence": [{"type": "artifact", "reference": "docs/checklist.md"}],
            "feedback_to_requester": {
                "summary": "Execucao iniciada",
                "status_note": "Em andamento",
            },
            "next_action": "finalizar minuta",
            "created_at": "2026-04-06T00:00:00Z",
            "updated_at": "2026-04-06T00:00:10Z",
        }

        validate_task_contract(task)

    def test_validate_task_contract_requires_blocker_reason_when_blocked(self) -> None:
        blocked_task = {
            "task_id": "task-002",
            "root_task_id": "task-001",
            "mission_id": "M-002",
            "title": "Executar deploy",
            "description": "Executar deploy no core",
            "requested_by": "flynn",
            "owned_by": "zelador",
            "status": "blocked",
            "priority": "critica",
            "acceptance_criteria": ["deploy concluido"],
            "evidence": [{"type": "log", "reference": "logs/deploy.log"}],
            "feedback_to_requester": {
                "summary": "Bloqueio em dependencia",
                "status_note": "Aguardando aprovacao",
            },
            "next_action": "solicitar aprovacao do oraculo",
            "created_at": "2026-04-06T00:00:00Z",
            "updated_at": "2026-04-06T00:00:10Z",
        }

        with self.assertRaises(ValueError):
            validate_task_contract(blocked_task)

    def test_validate_skill_contract_accepts_validated_payload(self) -> None:
        skill = {
            "skill_id": "skill.health_check",
            "name": "Health Check",
            "version": "1.0.0",
            "summary": "Executa verificacoes de saude em endpoints padrao.",
            "owner_agent": "zelador",
            "category": "infra",
            "input_contract": {"type": "http-json"},
            "output_contract": {"type": "json"},
            "safety_class": "low_risk",
            "allowed_for_classes": ["founder", "program"],
            "forbidden_for_classes": ["person"],
            "dependencies": ["httpx"],
            "tests_required": ["test_health_ok"],
            "validation_protocol": ["health check em staging"],
            "rollout_policy": "staged",
            "rollback_policy": ["reverter atribuicao"],
            "status": "validated",
            "validated_by": ["oraculo", "zelador"],
            "validated_at": "2026-04-06T00:00:00Z",
        }

        validate_skill_contract(skill)

    def test_validate_skill_contract_rejects_missing_validated_at(self) -> None:
        skill = {
            "skill_id": "skill.code_patch",
            "name": "Code Patch",
            "version": "1.0.0",
            "summary": "Aplica patches controlados em arquivos permitidos.",
            "owner_agent": "arquiteto",
            "category": "coding",
            "input_contract": {},
            "output_contract": {},
            "safety_class": "high_risk",
            "allowed_for_classes": ["founder"],
            "dependencies": ["git"],
            "tests_required": ["test_patch_guardrails"],
            "validation_protocol": ["double approval"],
            "rollout_policy": "canary",
            "rollback_policy": ["git revert"],
            "status": "validated",
            "validated_by": ["oraculo"],
        }

        with self.assertRaises(ValueError):
            validate_skill_contract(skill)

    def test_ensure_disc_autonomy_extensions_preserves_existing_fields(self) -> None:
        disc = {
            "schema_version": "1.0",
            "agent": {"name": "flynn"},
            "active_work": {"current_role": "leader"},
        }

        normalized = ensure_disc_autonomy_extensions(
            disc,
            default_report_to="delphus",
            default_role="executor",
            default_max_parallel_tasks=5,
            default_escalation_targets=["oraculo"],
        )

        self.assertEqual(normalized["schema_version"], "1.0")
        self.assertEqual(normalized["active_work"]["current_role"], "leader")
        self.assertEqual(normalized["active_work"]["current_status"], "idle")
        self.assertEqual(normalized["delegation_profile"]["max_parallel_tasks"], 5)
        self.assertEqual(normalized["skills_profile"]["assigned_skills"], [])
        self.assertEqual(normalized["feedback_channel"]["default_report_to"], "delphus")


if __name__ == "__main__":
    unittest.main()
