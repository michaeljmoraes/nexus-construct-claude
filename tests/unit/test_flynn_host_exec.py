"""Unit tests for Flynn host command execution capability."""
from __future__ import annotations

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]


class FlynnHostExecTest(unittest.TestCase):
    """Guard the host execution plumbing for Flynn."""

    def test_host_exec_module_exists(self) -> None:
        host_exec_file = ROOT / "agents" / "flynn" / "host_exec.py"
        source = host_exec_file.read_text(encoding="utf-8")
        self.assertIn("executar_comando", source)
        self.assertIn("FLYNN_HOST_EXEC_ENABLED", source)

    def test_flynn_api_exposes_host_exec_endpoint(self) -> None:
        api_file = ROOT / "agents" / "flynn" / "api.py"
        source = api_file.read_text(encoding="utf-8")
        self.assertIn('@app.post("/executar-host")', source)

    def test_flynn_dna_marks_host_exec_default_disabled(self) -> None:
        dna_file = ROOT / "agents" / "flynn" / "dna.yaml"
        source = dna_file.read_text(encoding="utf-8")
        self.assertIn("host_exec_ativo: false", source)


if __name__ == "__main__":
    unittest.main()