"""Unit tests for DEM operational baseline contract."""
from __future__ import annotations

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]


class DemOperationalBaselineTest(unittest.TestCase):
    """Guard DEM parity with mission/log/audit baseline."""

    def test_dem_exposes_sync_async_mission_endpoints(self) -> None:
        api_file = ROOT / "agents" / "cosmology" / "deus_ex_machina" / "api.py"
        source = api_file.read_text(encoding="utf-8")

        self.assertIn('@app.post("/missao")', source)
        self.assertIn("executar_async", source)
        self.assertIn('@app.get("/missao/{missao_id}")', source)
        self.assertIn('@app.get("/ultima-execucao")', source)

    def test_dem_exposes_disc_and_host_exec(self) -> None:
        api_file = ROOT / "agents" / "cosmology" / "deus_ex_machina" / "api.py"
        source = api_file.read_text(encoding="utf-8")

        self.assertIn('@app.get("/disc")', source)
        self.assertIn('@app.post("/executar-host")', source)
        self.assertIn("DEM_HOST_EXEC_ENABLED", (ROOT / "agents" / "cosmology" / "deus_ex_machina" / "host_exec.py").read_text(encoding="utf-8"))

    def test_dem_missao_returns_telemetry_fields(self) -> None:
        api_file = ROOT / "agents" / "cosmology" / "deus_ex_machina" / "api.py"
        source = api_file.read_text(encoding="utf-8")

        self.assertIn("tempo_total_ms", source)
        self.assertIn("tokens_info", source)
        self.assertIn("tokens_breakdown", source)
        self.assertIn("classificacao", source)
        self.assertIn("workflow_candidates", source)
        self.assertIn("pipeline", source)


if __name__ == "__main__":
    unittest.main()
