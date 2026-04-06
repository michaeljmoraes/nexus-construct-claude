"""Contract tests for creation routing and naming heuristics."""

from __future__ import annotations

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]


class CreationRoutingContractTest(unittest.TestCase):
    """Protect critical heuristics for pessoa/programa creation flows."""

    def test_flynn_has_person_name_extractor(self) -> None:
        source = (ROOT / "agents" / "flynn" / "api.py").read_text(encoding="utf-8")
        self.assertIn("def _extrair_nome_agente_pessoa", source)
        self.assertIn('r"(?:agente\\s+pessoa\\s+)?chamad[oa]\\s+([A-Za-z][A-Za-z0-9_-]{1,63})"', source)
        self.assertIn('nome = _extrair_nome_agente_pessoa(missao, resposta)', source)

    def test_flynn_prioritizes_program_over_person_creation(self) -> None:
        source = (ROOT / "agents" / "flynn" / "api.py").read_text(encoding="utf-8")
        self.assertIn('if _deve_criar_programa(missao, resposta):', source)
        self.assertIn('return False', source)

    def test_dem_has_program_name_extractor_with_intent_map(self) -> None:
        source = (ROOT / "agents" / "cosmology" / "deus_ex_machina" / "api.py").read_text(encoding="utf-8")
        self.assertIn('def _extrair_nome_programa', source)
        self.assertIn('mapa_intencao = [', source)
        self.assertIn('r"\\bmatemat(?:ica|ico)?\\b', source)
        self.assertIn('r"(?:agente\\s+)?programa\\s+chamad[oa]\\s+([a-zA-Z0-9_-]+)"', source)

    def test_zelador_propagates_langfuse_env_to_created_agents(self) -> None:
        source = (ROOT / "agents" / "cosmology" / "zelador" / "api.py").read_text(encoding="utf-8")
        self.assertIn('langfuse_host = os.getenv("LANGFUSE_HOST"', source)
        self.assertIn('langfuse_public_key = os.getenv("LANGFUSE_PUBLIC_KEY"', source)
        self.assertIn('langfuse_secret_key = os.getenv("LANGFUSE_SECRET_KEY"', source)
        self.assertIn('"LANGFUSE_HOST": langfuse_host', source)
        self.assertIn('env["LANGFUSE_PUBLIC_KEY"] = langfuse_public_key', source)
        self.assertIn('env["LANGFUSE_SECRET_KEY"] = langfuse_secret_key', source)


if __name__ == "__main__":
    unittest.main()
