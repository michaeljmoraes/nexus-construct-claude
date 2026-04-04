"""Unit tests dedicated to Arquiteto purpose-disc behavior."""
from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import yaml


ROOT = Path(__file__).resolve().parents[2]
API_PATH = ROOT / "agents" / "cosmology" / "arquiteto" / "api.py"


class ArquitetoDiscTest(unittest.IsolatedAsyncioTestCase):
    """Guard Arquiteto-specific purpose-disc load, update and healing behavior."""

    @classmethod
    def setUpClass(cls) -> None:
        spec = importlib.util.spec_from_file_location("arquiteto_api_disc", API_PATH)
        if spec is None or spec.loader is None:
            raise RuntimeError("Unable to load Arquiteto API")
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        cls.module = module

    async def test_disco_proposito_is_loadable_and_updateable(self) -> None:
        disc = self.module._ler_disc_proposito()
        self.assertIn("purpose", disc)
        self.assertIn("current_focus", disc["purpose"])

        with tempfile.TemporaryDirectory() as tmp_dir:
            target = Path(tmp_dir) / "disc.yaml"
            with patch.object(self.module, "_DISC_PROPOSITO_PATH", target):
                self.module.disc_proposito = self.module._default_disc_proposito()
                updated = await self.module._atualizar_disc_proposito(
                    "Materializar agente de teste",
                    "Tomar iniciativa para criar um agente alinhado ao propósito.",
                    "contexto de teste",
                )

            self.assertTrue(target.exists())
            persisted = yaml.safe_load(target.read_text(encoding="utf-8"))
            self.assertEqual(persisted["purpose"]["current_focus"], "Materializar agente de teste")
            self.assertEqual(updated["purpose"]["initiative"], "Tomar iniciativa para criar um agente alinhado ao propósito.")

    def test_disco_proposito_malformed_yaml_is_auto_healed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            target = Path(tmp_dir) / "disc.yaml"
            target.write_text("purpose: [broken\n", encoding="utf-8")

            with patch.object(self.module, "_DISC_PROPOSITO_PATH", target):
                disc = self.module._ler_disc_proposito()

            self.assertIn("purpose", disc)
            self.assertIn("current_focus", disc["purpose"])
            healed = yaml.safe_load(target.read_text(encoding="utf-8"))
            self.assertEqual(healed["schema_version"], "1.0")
            self.assertIn("purpose", healed)
            self.assertIn("current_focus", healed["purpose"])


if __name__ == "__main__":
    unittest.main()
