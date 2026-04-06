"""Unit tests for Flynn queue cleanup administrative endpoint."""

from __future__ import annotations

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]


class FlynnQueueClearEndpointTest(unittest.TestCase):
    """Guard queue purge contract for administrative cleanup."""

    def test_flynn_exposes_queue_clear_endpoint(self) -> None:
        source = (ROOT / "agents" / "flynn" / "api.py").read_text(encoding="utf-8")
        self.assertIn('@app.post("/fila/limpar")', source)
        self.assertIn('async def limpar_fila', source)
        self.assertIn('somente_criacao: bool = True', source)

    def test_flynn_uses_creation_filter_helper(self) -> None:
        source = (ROOT / "agents" / "flynn" / "api.py").read_text(encoding="utf-8")
        self.assertIn('def _fila_item_eh_criacao_agente', source)
        self.assertIn('_texto_indica_criacao_agente(descricao)', source)
        self.assertIn('"escopo": escopo', source)
        self.assertIn('"removidas": removidas', source)

    def test_person_template_exposes_queue_clear_contract(self) -> None:
        source = (ROOT / "shared" / "arquiteto" / "templates" / "api.py.jinja2").read_text(encoding="utf-8")
        self.assertIn('@app.post("/fila/limpar")', source)
        self.assertIn('Agente sem fila interna de missões pendentes.', source)

    def test_program_matrix_exposes_queue_clear_contract(self) -> None:
        source = (ROOT / "agents" / "programas" / "calculadora" / "api.py").read_text(encoding="utf-8")
        self.assertIn('@app.post("/fila/limpar")', source)
        self.assertIn('Programa sem fila interna de missões pendentes.', source)

    def test_queue_cleaner_cli_targets_contract_endpoint(self) -> None:
        source = (ROOT / "tools" / "nx_clear_queue.py").read_text(encoding="utf-8")
        self.assertIn('/fila/limpar?somente_criacao=true', source)
        self.assertIn('--all-core', source)
        self.assertIn('DEFAULT_AGENT_URLS', source)


if __name__ == "__main__":
    unittest.main()
