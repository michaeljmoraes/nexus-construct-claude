"""Unit tests for the NA9 continuity rollout."""
from __future__ import annotations

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]


class NA9RolloutTest(unittest.TestCase):
    """Validate the shared generator and current agents expose NA9."""

    def test_generator_includes_na9_template(self) -> None:
        generator_file = ROOT / "shared" / "arquiteto" / "neuro_generator.py"
        source = generator_file.read_text(encoding="utf-8")
        self.assertIn("na9_proposito", source)

    def test_current_agents_have_na9_modules(self) -> None:
        expected = [
            ROOT / "agents" / "story" / "neuro" / "na9_proposito.py",
            ROOT / "agents" / "researcher" / "neuro" / "na9_proposito.py",
            ROOT / "agents" / "cosmology" / "arquiteto" / "neuro" / "na9_proposito.py",
            ROOT / "agents" / "cosmology" / "oraculo" / "neuro" / "na9_proposito.py",
            ROOT / "agents" / "cosmology" / "deus_ex_machina" / "neuro" / "na9_proposito.py",
            ROOT / "agents" / "flynn" / "neuro" / "na9_proposito.py",
        ]

        for path in expected:
            with self.subTest(path=path):
                self.assertTrue(path.exists(), msg=f"Missing NA9 module: {path}")

    def test_flynn_pipeline_and_na1_use_continuity(self) -> None:
        cpf_source = (ROOT / "agents" / "flynn" / "cpf.py").read_text(encoding="utf-8")
        na1_source = (ROOT / "agents" / "flynn" / "neuro" / "na1_cpf.py").read_text(encoding="utf-8")

        self.assertIn("na9_continuity", cpf_source)
        self.assertIn("na9_proposito", cpf_source)
        self.assertIn("na9_contexto", na1_source)

    def test_all_na1s_block_social_fabrication(self) -> None:
        paths = [
            ROOT / "shared" / "arquiteto" / "templates" / "na1_cpf.py.jinja2",
            ROOT / "agents" / "story" / "neuro" / "na1_cpf.py",
            ROOT / "agents" / "researcher" / "neuro" / "na1_cpf.py",
            ROOT / "agents" / "cosmology" / "arquiteto" / "neuro" / "na1_cpf.py",
            ROOT / "agents" / "cosmology" / "oraculo" / "neuro" / "na1_cpf.py",
            ROOT / "agents" / "cosmology" / "deus_ex_machina" / "neuro" / "na1_cpf.py",
            ROOT / "agents" / "flynn" / "neuro" / "na1_cpf.py",
        ]

        for path in paths:
            with self.subTest(path=path):
                source = path.read_text(encoding="utf-8")
                self.assertIn("Twitter", source)
                self.assertIn("LinkedIn", source)
                self.assertIn("indisponível", source)


if __name__ == "__main__":
    unittest.main()