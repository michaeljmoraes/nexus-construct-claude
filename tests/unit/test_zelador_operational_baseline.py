"""Unit tests for Zelador operational baseline and mission contract."""
from __future__ import annotations

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]


class ZeladorOperationalBaselineTest(unittest.TestCase):
    """Guard operational parity for Zelador mission handling."""

    def test_zelador_exposes_sync_async_mission_endpoints(self) -> None:
        api_file = ROOT / "agents" / "cosmology" / "zelador" / "api.py"
        source = api_file.read_text(encoding="utf-8")

        self.assertIn('@app.post("/missao")', source)
        self.assertIn('@app.get("/missao/{missao_id}")', source)
        self.assertIn('@app.get("/ultima-execucao")', source)

    def test_zelador_missao_returns_operational_telemetry(self) -> None:
        api_file = ROOT / "agents" / "cosmology" / "zelador" / "api.py"
        source = api_file.read_text(encoding="utf-8")

        self.assertIn("tempo_total_ms", source)
        self.assertIn("tokens_info", source)
        self.assertIn("tokens_breakdown", source)
        self.assertIn("classificacao", source)
        self.assertIn("workflow_candidates", source)
        self.assertIn("pipeline", source)

    def test_zelador_has_disc_and_playbook_load(self) -> None:
        api_file = ROOT / "agents" / "cosmology" / "zelador" / "api.py"
        source = api_file.read_text(encoding="utf-8")

        self.assertIn("disc.yaml", source)
        self.assertIn("playbook_local.yaml", source)
        self.assertIn("Auto-heal", source)

    def test_zelador_host_exec_guardrails_exist(self) -> None:
        api_file = ROOT / "agents" / "cosmology" / "zelador" / "api.py"
        source = api_file.read_text(encoding="utf-8")

        self.assertIn("ZELADOR_HOST_EXEC_ENABLED", source)
        self.assertIn('@app.post("/executar-host")', source)
        self.assertIn("comando", source)

    def test_zelador_registro_matriz_is_idempotent(self) -> None:
        api_file = ROOT / "agents" / "cosmology" / "zelador" / "api.py"
        source = api_file.read_text(encoding="utf-8")

        self.assertIn("def _registrar_agente_monitoramento", source)
        self.assertIn('"ja_registrado"', source)


if __name__ == "__main__":
    unittest.main()
