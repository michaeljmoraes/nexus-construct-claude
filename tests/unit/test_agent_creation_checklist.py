"""Unit tests for the agent creation checklist health checks."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
SCRIPT_PATH = ROOT / "tools" / "nx_agent_creation_checklist.py"


class AgentCreationChecklistTest(unittest.TestCase):
    """Validate endpoint selection used by health checks."""

    @classmethod
    def setUpClass(cls) -> None:
        spec = importlib.util.spec_from_file_location("nx_agent_creation_checklist", SCRIPT_PATH)
        if spec is None or spec.loader is None:
            raise RuntimeError("Unable to load nx_agent_creation_checklist.py")
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        cls.module = module

    def test_check_health_uses_fast_flynn_health_query(self) -> None:
        """Flynn health should use reduced neuron timeout to avoid preflight stalls."""

        called_urls: list[str] = []

        def fake_request(url: str, method: str = "GET", body=None, timeout: float = 5.0):
            called_urls.append(url)
            return 200, {"status": "vivo"}, ""

        with patch.object(self.module, "_request_json", side_effect=fake_request):
            result = self.module.check_health("flynn", timeout=5.0)

        self.assertTrue(result.ok)
        self.assertTrue(called_urls)
        self.assertIn("/health?neuron_timeout_seconds=1.0", called_urls[0])

    def test_check_health_keeps_default_for_other_agents(self) -> None:
        """Other agents should keep standard /health endpoint."""

        called_urls: list[str] = []

        def fake_request(url: str, method: str = "GET", body=None, timeout: float = 5.0):
            called_urls.append(url)
            return 200, {"status": "vivo"}, ""

        with patch.object(self.module, "_request_json", side_effect=fake_request):
            result = self.module.check_health("arquiteto", timeout=5.0)

        self.assertTrue(result.ok)
        self.assertTrue(called_urls)
        self.assertTrue(called_urls[0].endswith("/health"))

    def test_check_endpoint_presence_uses_openapi_paths(self) -> None:
        def fake_request(url: str, method: str = "GET", body=None, timeout: float = 5.0):
            return 200, {"paths": {"/criar-agente": {"post": {}}}}, ""

        with patch.object(self.module, "_request_json", side_effect=fake_request):
            result = self.module.check_endpoint_presence("arquiteto", "/criar-agente", timeout=5.0)

        self.assertTrue(result.ok)
        self.assertIn("OPENAPI", result.details)
        self.assertIn("encontrado", result.details)

    def test_check_endpoint_presence_fails_when_path_missing(self) -> None:
        def fake_request(url: str, method: str = "GET", body=None, timeout: float = 5.0):
            return 200, {"paths": {"/health": {"get": {}}}}, ""

        with patch.object(self.module, "_request_json", side_effect=fake_request):
            result = self.module.check_endpoint_presence("oraculo", "/validar-proposito", timeout=5.0)

        self.assertFalse(result.ok)
        self.assertIn("ausente", result.details)


if __name__ == "__main__":
    unittest.main()
