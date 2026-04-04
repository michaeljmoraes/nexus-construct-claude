"""Unit tests for Oráculo onboarding certification contract."""
from __future__ import annotations

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]


class OraculoOnboardingCertificationTest(unittest.TestCase):
    """Ensure Oráculo exposes canonical onboarding certification checks."""

    def test_oraculo_exposes_certification_endpoint(self) -> None:
        api_file = ROOT / "agents" / "cosmology" / "oraculo" / "api.py"
        source = api_file.read_text(encoding="utf-8")

        self.assertIn('@app.post("/certificar-onboarding")', source)
        self.assertIn("class CertificarOnboardingRequest", source)

    def test_oraculo_checks_canonical_criteria(self) -> None:
        api_file = ROOT / "agents" / "cosmology" / "oraculo" / "api.py"
        source = api_file.read_text(encoding="utf-8")

        self.assertIn("Nascimento", source)
        self.assertIn("Despertar", source)
        self.assertIn("Treinamento", source)
        self.assertIn("Teste Smith", source)
        self.assertIn("Certificação", source)
        self.assertIn("Buddy inativo", source)

    def test_oraculo_exposes_operational_audit_and_disk(self) -> None:
        api_file = ROOT / "agents" / "cosmology" / "oraculo" / "api.py"
        source = api_file.read_text(encoding="utf-8")

        self.assertIn('@app.get("/disc")', source)
        self.assertIn('@app.get("/ultima-execucao")', source)
        self.assertIn("Disco de propósito", source)

    def test_oraculo_missao_returns_operational_telemetry(self) -> None:
        api_file = ROOT / "agents" / "cosmology" / "oraculo" / "api.py"
        source = api_file.read_text(encoding="utf-8")

        self.assertIn("tempo_total_ms", source)
        self.assertIn("tokens_info", source)
        self.assertIn("tokens_breakdown", source)
        self.assertIn("classificacao", source)
        self.assertIn("workflow_candidates", source)

    def test_oraculo_supports_fast_path_classification(self) -> None:
        api_file = ROOT / "agents" / "cosmology" / "oraculo" / "api.py"
        source = api_file.read_text(encoding="utf-8")

        self.assertIn("deterministica", source)
        self.assertIn("cognitiva", source)
        self.assertIn("ambigua", source)
        self.assertIn("fast-path", source)

    def test_oraculo_validar_proposito_has_timeout_fallback(self) -> None:
        api_file = ROOT / "agents" / "cosmology" / "oraculo" / "api.py"
        source = api_file.read_text(encoding="utf-8")

        self.assertIn("asyncio.wait_for", source)
        self.assertIn("_validacao_proposito_deterministica", source)
        self.assertIn("modo_validacao", source)
        self.assertIn("cpf_timeout", source)


if __name__ == "__main__":
    unittest.main()
