"""Unit tests for shared task context helpers."""

from __future__ import annotations

import unittest

from shared.disc import apply_task_to_disc, build_task_context, build_task_record


class DiscTaskContextTest(unittest.TestCase):
    """Validate mission/task correlation helpers."""

    def test_build_task_context_uses_incoming_ids_when_provided(self) -> None:
        context = build_task_context(
            mission_id="MA-001",
            requested_by="flynn",
            owned_by="arquiteto",
            incoming_task_id="task-42",
            incoming_parent_task_id="task-10",
            incoming_root_task_id="task-1",
        )

        self.assertEqual(context["task_id"], "task-42")
        self.assertEqual(context["parent_task_id"], "task-10")
        self.assertEqual(context["root_task_id"], "task-1")
        self.assertEqual(context["mission_id"], "MA-001")

    def test_build_task_context_falls_back_to_mission_id(self) -> None:
        context = build_task_context(
            mission_id="ZL-ABC123",
            requested_by="flynn",
            owned_by="zelador",
        )

        self.assertEqual(context["task_id"], "ZL-ABC123")
        self.assertEqual(context["root_task_id"], "ZL-ABC123")
        self.assertIsNone(context["parent_task_id"])

    def test_build_task_record_generates_valid_contract(self) -> None:
        context = build_task_context(
            mission_id="ML-010",
            requested_by="delphus",
            owned_by="flynn",
        )

        record = build_task_record(
            task_context=context,
            title="Missao Flynn",
            description="Executar tarefa",
            status="in_progress",
            current_role="leader",
            acceptance_criteria=["resposta registrada"],
            evidence=[{"type": "log", "reference": "missao:ML-010"}],
            summary="iniciada",
            status_note="in_progress",
            next_action="continuar execucao",
        )

        self.assertEqual(record["task_id"], "ML-010")
        self.assertEqual(record["status"], "in_progress")
        self.assertEqual(record["feedback_to_requester"]["summary"], "iniciada")

    def test_apply_task_to_disc_updates_active_work(self) -> None:
        context = build_task_context(
            mission_id="MA-777",
            requested_by="flynn",
            owned_by="arquiteto",
        )
        disc = {"schema_version": "1.0", "agent": {"name": "arquiteto"}}

        updated = apply_task_to_disc(
            disc,
            task_context=context,
            role="executor",
            status="in_progress",
            blockers=[],
            default_report_to="flynn",
            default_max_parallel_tasks=3,
            default_escalation_targets=["oraculo"],
        )

        self.assertEqual(updated["active_work"]["current_task_id"], "MA-777")
        self.assertEqual(updated["active_work"]["current_role"], "executor")
        self.assertEqual(updated["active_work"]["current_status"], "in_progress")
        self.assertEqual(updated["feedback_channel"]["default_report_to"], "flynn")


if __name__ == "__main__":
    unittest.main()
