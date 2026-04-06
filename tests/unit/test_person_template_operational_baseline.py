"""Unit tests for person agent API template baseline."""
from __future__ import annotations

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]


class PersonTemplateOperationalBaselineTest(unittest.TestCase):
    """Ensure new person agents are generated with the operational baseline."""

    def test_template_exposes_disc_and_audit_endpoints(self) -> None:
        template_file = ROOT / "shared" / "arquiteto" / "templates" / "api.py.jinja2"
        source = template_file.read_text(encoding="utf-8")

        self.assertIn('@app.get("/disc")', source)
        self.assertIn('@app.get("/ultima-execucao")', source)

    def test_template_missao_contains_telemetry_contract(self) -> None:
        template_file = ROOT / "shared" / "arquiteto" / "templates" / "api.py.jinja2"
        source = template_file.read_text(encoding="utf-8")

        self.assertIn("tempo_total_ms", source)
        self.assertIn("tokens_info", source)
        self.assertIn("tokens_breakdown", source)
        self.assertIn("classificacao", source)
        self.assertIn("workflow_candidates", source)
        self.assertIn("pipeline", source)
        self.assertIn("missao_id", source)

    def test_template_uses_disc_playbook_and_autoheal(self) -> None:
        template_file = ROOT / "shared" / "arquiteto" / "templates" / "api.py.jinja2"
        source = template_file.read_text(encoding="utf-8")

        self.assertIn("disc.yaml", source)
        self.assertIn("playbook_local.yaml", source)
        self.assertIn("Auto-heal", source)
        self.assertIn("deterministica", source)
        self.assertIn("cognitiva", source)
        self.assertIn("ambigua", source)


if __name__ == "__main__":
    unittest.main()
