"""Unit tests for Arquiteto <-> Oráculo contract."""
from __future__ import annotations

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]


class ArquitetoOraculoContractTest(unittest.TestCase):
    """Guarantee purpose validation contract before materialization."""

    def test_arquiteto_calls_oraculo_before_creation(self) -> None:
        """Arquiteto must call Oráculo /validar-proposito before creating files."""

        api_file = ROOT / "agents" / "cosmology" / "arquiteto" / "api.py"
        source = api_file.read_text(encoding="utf-8")

        self.assertIn("_validar_proposito_com_oraculo", source)
        self.assertIn("/validar-proposito", source)

    def test_arquiteto_has_explicit_block_on_rejection(self) -> None:
        """Arquiteto should block creation when Oráculo rejects purpose."""

        api_file = ROOT / "agents" / "cosmology" / "arquiteto" / "api.py"
        source = api_file.read_text(encoding="utf-8")

        self.assertIn("bloqueado_por_oraculo", source)
        self.assertIn("validação de propósito reprovada", source)

    def test_oraculo_exposes_validation_endpoint(self) -> None:
        """Oráculo API must keep /validar-proposito available for Arquiteto."""

        api_file = ROOT / "agents" / "cosmology" / "oraculo" / "api.py"
        source = api_file.read_text(encoding="utf-8")

        self.assertIn('@app.post("/validar-proposito")', source)
        self.assertIn("aprovado", source)


if __name__ == "__main__":
    unittest.main()
