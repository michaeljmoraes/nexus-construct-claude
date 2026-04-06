"""Unit tests for Researcher operational baseline contract."""
from __future__ import annotations

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]


class ResearcherOperationalBaselineTest(unittest.TestCase):
    """Guard Researcher parity with founder/person baseline for mission handling."""

    def test_researcher_exposes_disc_and_audit_endpoints(self) -> None:
        api_file = ROOT / "agents" / "researcher" / "api.py"
        source = api_file.read_text(encoding="utf-8")

        self.assertIn('@app.get("/disc")', source)
        self.assertIn('@app.get("/ultima-execucao")', source)

    def test_researcher_missao_returns_operational_telemetry(self) -> None:
        api_file = ROOT / "agents" / "researcher" / "api.py"
        source = api_file.read_text(encoding="utf-8")

        self.assertIn("tempo_total_ms", source)
        self.assertIn("tokens_info", source)
        self.assertIn("tokens_breakdown", source)
        self.assertIn("classificacao", source)
        self.assertIn("workflow_candidates", source)
        self.assertIn("pipeline", source)
        self.assertIn("missao_id", source)

    def test_researcher_uses_disc_playbook_and_autoheal(self) -> None:
        api_file = ROOT / "agents" / "researcher" / "api.py"
        source = api_file.read_text(encoding="utf-8")

        self.assertIn("disc.yaml", source)
        self.assertIn("playbook_local.yaml", source)
        self.assertIn("Auto-heal", source)
        self.assertIn("deterministica", source)
        self.assertIn("cognitiva", source)
        self.assertIn("ambigua", source)


if __name__ == "__main__":
    unittest.main()
