"""Unit tests for Flynn delegation and cold-mode configuration."""
from __future__ import annotations

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]


class FlynnDelegationTest(unittest.TestCase):
    """Guard delegation plumbing and cold-mode intent for Flynn."""

    def test_delegation_module_exists(self) -> None:
        """Flynn should have a dedicated delegation module."""

        delegation_file = ROOT / "agents" / "flynn" / "delegation.py"
        source = delegation_file.read_text(encoding="utf-8")
        self.assertIn("delegar_para_arquiteto", source)
        self.assertIn("delegar_para_zelador", source)
        self.assertIn("delegar_para_oraculo", source)
        self.assertIn("delegar_para_dem", source)

    def test_flynn_has_cold_mode_enabled(self) -> None:
        """Flynn DNA must keep emotional mode disabled for now."""

        dna_file = ROOT / "agents" / "flynn" / "dna.yaml"
        source = dna_file.read_text(encoding="utf-8")
        self.assertIn("qe_nivel: baixo", source)
        self.assertIn("modo_humano_ativo: false", source)

    def test_flynn_api_exposes_delegation_endpoint(self) -> None:
        """Flynn API should expose a generic delegation endpoint."""

        api_file = ROOT / "agents" / "flynn" / "api.py"
        source = api_file.read_text(encoding="utf-8")
        self.assertIn('@app.post("/delegar")', source)


if __name__ == "__main__":
    unittest.main()
