"""Unit tests for Flynn action routing."""
from __future__ import annotations

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]


class FlynnActionRouterTest(unittest.TestCase):
    """Validate the intent router used by Flynn."""

    def test_action_router_exists(self) -> None:
        router_file = ROOT / "agents" / "flynn" / "action_router.py"
        source = router_file.read_text(encoding="utf-8")
        self.assertIn("planear", source)
        self.assertIn("executar_host", source)
        self.assertIn("criar_script", source)
        self.assertIn("delegar", source)

    def test_api_uses_action_router(self) -> None:
        api_file = ROOT / "agents" / "flynn" / "api.py"
        source = api_file.read_text(encoding="utf-8")
        self.assertIn("acao_planejada", source)
        self.assertIn("acao_executada", source)

    def test_api_exposes_unified_action_contract(self) -> None:
        """Flynn mission payload should expose explicit action fields."""

        api_file = ROOT / "agents" / "flynn" / "api.py"
        source = api_file.read_text(encoding="utf-8")
        self.assertIn("tipo_acao", source)
        self.assertIn("destino", source)
        self.assertIn("comando", source)
        self.assertIn("script_nome", source)
        self.assertIn("script_conteudo", source)
        self.assertIn("auto_executar", source)

    def test_dna_enables_auto_exec_flag(self) -> None:
        dna_file = ROOT / "agents" / "flynn" / "dna.yaml"
        source = dna_file.read_text(encoding="utf-8")
        self.assertIn("auto_exec_ativa: true", source)


if __name__ == "__main__":
    unittest.main()