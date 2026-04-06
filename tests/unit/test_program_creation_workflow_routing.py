"""Guards for canonical program-creation workflow: Flynn -> DEM -> Arquiteto."""
from __future__ import annotations

import ast
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]


class ProgramCreationWorkflowRoutingTest(unittest.TestCase):
    """Ensure source-level contracts for program creation delegation remain stable."""

    def test_flynn_prioritizes_program_creation_before_agent_creation(self) -> None:
        """When mission text indicates program creation, Flynn should route to DEM first."""

        api_file = ROOT / "agents" / "flynn" / "api.py"
        source = api_file.read_text(encoding="utf-8")

        self.assertIn("criar_programa_detectado = _deve_criar_programa", source)
        self.assertIn("criar_agente_detectado = _deve_criar_agente", source)
        self.assertIn('destino="dem"', source)
        self.assertIn('destino="arquiteto"', source)

        idx_program = source.index("and criar_programa_detectado")
        idx_agente = source.index("and criar_agente_detectado")
        self.assertLess(idx_program, idx_agente)

    def test_dem_delegates_program_creation_to_arquiteto_with_program_type(self) -> None:
        """DEM must call Arquiteto /criar-agente with tipo=programa payload."""

        api_file = ROOT / "agents" / "cosmology" / "deus_ex_machina" / "api.py"
        source = api_file.read_text(encoding="utf-8")

        self.assertIn('"tipo": "programa"', source)
        self.assertIn('f"{arquiteto_url}/criar-agente"', source)
        self.assertIn("_texto_indica_criacao_programa", source)

    def test_files_remain_valid_python(self) -> None:
        """Quick syntax safety for edited runtime files."""

        flynn_api = ROOT / "agents" / "flynn" / "api.py"
        dem_api = ROOT / "agents" / "cosmology" / "deus_ex_machina" / "api.py"
        ast.parse(flynn_api.read_text(encoding="utf-8"))
        ast.parse(dem_api.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
