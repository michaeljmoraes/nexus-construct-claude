"""Unit tests for Zelador/Flynn health integration behavior."""
from __future__ import annotations

import ast
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]


class ZeladorFlynnBehaviorTest(unittest.TestCase):
    """Guard critical behavior that impacts Zelador call volume."""

    def test_flynn_health_uses_agentes_vivos_field(self) -> None:
        """Flynn health path must parse Zelador response by `agentes_vivos`."""

        api_file = ROOT / "agents" / "flynn" / "api.py"
        source = api_file.read_text(encoding="utf-8")
        self.assertIn("agentes_vivos", source)

    def test_zelador_has_agentes_cache_ttl_config(self) -> None:
        """Zelador should define a cache TTL for /agentes responses."""

        api_file = ROOT / "agents" / "cosmology" / "zelador" / "api.py"
        source = api_file.read_text(encoding="utf-8")
        self.assertIn("ZELADOR_AGENTES_CACHE_TTL", source)

    def test_flynn_panel_polling_not_too_aggressive(self) -> None:
        """Panel polling should avoid very short intervals for health/log refresh."""

        panel_file = ROOT / "agents" / "flynn" / "static" / "panel.html"
        source = panel_file.read_text(encoding="utf-8")
        self.assertIn("setInterval(fetchHealth,15000)", source)
        self.assertIn("setInterval(fetchEstado,10000)", source)

    def test_flynn_file_is_valid_python_after_changes(self) -> None:
        """Ensure quick syntax safety for Flynn API edits."""

        api_file = ROOT / "agents" / "flynn" / "api.py"
        source = api_file.read_text(encoding="utf-8")
        ast.parse(source)


if __name__ == "__main__":
    unittest.main()
