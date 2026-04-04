"""Unit tests for the Nexus workflow catalog."""
from __future__ import annotations

import unittest

from shared.nexus_workflows import (
    WORKFLOWS,
    get_workflow,
    list_workflows,
    match_workflows,
    workflow_catalog_summary,
)


class NexusWorkflowCatalogTest(unittest.TestCase):
    """Guard the canonical workflow catalog and matching helpers."""

    def test_catalog_contains_broad_civilization_flows(self) -> None:
        self.assertGreaterEqual(len(WORKFLOWS), 20)

        expected_slugs = {
            "protocol_51_business_creation",
            "agent_birth_materialization",
            "onboarding_five_phase",
            "challenge_protocol",
            "clone_spawn_mission",
            "endo_tensei_resurrection",
            "legacy_publication",
            "world_event_broadcast",
        }

        self.assertTrue(expected_slugs.issubset({workflow.slug for workflow in WORKFLOWS}))

    def test_get_workflow_returns_canonical_definition(self) -> None:
        workflow = get_workflow("protocol_51_business_creation")

        self.assertIsNotNone(workflow)
        self.assertEqual(workflow.slug, "protocol_51_business_creation")
        self.assertEqual(workflow.scope, "nucleo")
        self.assertIn("criação dinâmica", workflow.nome.lower())

    def test_list_workflows_filters_by_scope(self) -> None:
        onboarding = list_workflows(scope="onboarding")

        self.assertTrue(onboarding)
        self.assertTrue(all(workflow.scope == "onboarding" for workflow in onboarding))

    def test_match_workflows_prefers_creation_and_deployment_flows(self) -> None:
        matches = match_workflows("criar agente de teste e implantar em nova vila", limit=5)
        slugs = [match.workflow.slug for match in matches]

        self.assertIn("agent_birth_materialization", slugs)
        self.assertIn("agent_deployment_isolation", slugs)
        self.assertIn("protocol_51_business_creation", slugs)

    def test_match_workflows_identifies_clone_flow(self) -> None:
        matches = match_workflows("spawn de clones para testar formatos em paralelo", limit=5)
        slugs = [match.workflow.slug for match in matches]

        self.assertIn("clone_spawn_mission", slugs)
        self.assertIn("batch_clone_processing", slugs)

    def test_catalog_summary_reports_expected_axes(self) -> None:
        summary = workflow_catalog_summary()

        self.assertGreaterEqual(summary["total"], 20)
        self.assertIn("nucleo", summary["scopes"])
        self.assertIn("shared", summary["scopes"])
        self.assertIn("execucao", summary["workflow_classes"])


if __name__ == "__main__":
    unittest.main()
