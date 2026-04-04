"""Unit tests for Arquiteto host execution contract."""
from __future__ import annotations

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]


class ArquitetoHostExecTest(unittest.TestCase):
    """Ensure Arquiteto can execute host commands with policy guardrails."""

    def test_arquiteto_has_host_exec_endpoint(self) -> None:
        api_file = ROOT / "agents" / "cosmology" / "arquiteto" / "api.py"
        source = api_file.read_text(encoding="utf-8")

        self.assertIn('@app.post("/executar-host")', source)
        self.assertIn("HostExecRequest", source)

    def test_arquiteto_host_exec_uses_env_flag(self) -> None:
        helper_file = ROOT / "agents" / "cosmology" / "arquiteto" / "host_exec.py"
        source = helper_file.read_text(encoding="utf-8")

        self.assertIn("ARQUITETO_HOST_EXEC_ENABLED", source)
        self.assertIn("ARQUITETO_HOST_EXEC_ALLOWLIST", source)
        self.assertIn("ARQUITETO_HOST_EXEC_BLOCK_PATTERNS", source)


if __name__ == "__main__":
    unittest.main()
