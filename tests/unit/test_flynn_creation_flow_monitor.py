"""Unit tests for the Flynn creation-flow monitor fallback logic."""
from __future__ import annotations

import importlib.util
import sys
from datetime import datetime, timedelta
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
SCRIPT_PATH = ROOT / "scripts" / "temp_tools" / "monitor_creation_flow.py"


class FlynnCreationFlowMonitorTest(unittest.TestCase):
    """Guard the HTTP fallback used when Docker is unavailable in Flynn."""

    @classmethod
    def setUpClass(cls) -> None:
        spec = importlib.util.spec_from_file_location("monitor_creation_flow", SCRIPT_PATH)
        if spec is None or spec.loader is None:
            raise RuntimeError("Unable to load monitor_creation_flow.py")
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        cls.module = module

    def _activity(self, minutes_ago: int, message: str) -> list[dict[str, str]]:
        ts = (datetime.now() - timedelta(minutes=minutes_ago)).strftime("%H:%M:%S")
        return [{"ts": ts, "msg": message}]

    def test_http_monitor_reports_stall_when_flynn_is_active_too_long(self) -> None:
        """Active Flynn without recent progress should be flagged."""

        states, overall_ok = self.module._avaliar_monitor_http(  # type: ignore[attr-defined]
            {"status_code": 200, "status": "vivo"},
            {"missao_atual": "Criar um agente de teste", "em_execucao": True},
            {
                "atividade_recente": self._activity(20, "Missão [ML-001]: Criar um agente de teste"),
                "missoes": [{"status": "progress", "missao": "Criar um agente de teste"}],
            },
            {
                "founder-architect": (200, {"status": "vivo"}, ""),
                "founder-oracle": (200, {"status": "vivo"}, ""),
                "founder-caretaker": (200, {"status": "vivo"}, ""),
            },
            10,
        )

        self.assertFalse(overall_ok)
        self.assertTrue(states["avatar-flynn"].mission_received)
        self.assertFalse(states["avatar-flynn"].health_ok)

    def test_http_monitor_accepts_quiet_healthy_services(self) -> None:
        """Healthy services without active mission should pass."""

        states, overall_ok = self.module._avaliar_monitor_http(  # type: ignore[attr-defined]
            {"status_code": 200, "status": "vivo"},
            {"missao_atual": "", "em_execucao": False},
            {"atividade_recente": [], "missoes": []},
            {
                "founder-architect": (200, {"status": "vivo"}, ""),
                "founder-oracle": (200, {"status": "vivo"}, ""),
                "founder-caretaker": (200, {"status": "vivo"}, ""),
            },
            10,
        )

        self.assertTrue(overall_ok)
        self.assertTrue(states["avatar-flynn"].health_ok)
        self.assertTrue(states["founder-architect"].health_ok)
        self.assertTrue(states["founder-oracle"].health_ok)
        self.assertTrue(states["founder-caretaker"].health_ok)


if __name__ == "__main__":
    unittest.main()
