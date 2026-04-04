"""Unit tests for Flynn's Nexus-first knowledge retrieval path."""
from __future__ import annotations

from pathlib import Path
import unittest

from shared.nexus_knowledge import chunk_text, should_index_path


ROOT = Path(__file__).resolve().parents[2]


class FlynnNexusKnowledgeTest(unittest.TestCase):
    """Guard the internal RAG plumbing used by Flynn."""

    def test_shared_rag_module_exists(self) -> None:
        module_file = ROOT / "shared" / "nexus_knowledge.py"
        source = module_file.read_text(encoding="utf-8")
        self.assertIn("class NexusKnowledgeRAG", source)
        self.assertIn("async def index_corpus", source)
        self.assertIn("async def build_context", source)

    def test_na8_populates_nexus_knowledge(self) -> None:
        na8_file = ROOT / "agents" / "flynn" / "neuro" / "na8_consciencia.py"
        source = na8_file.read_text(encoding="utf-8")
        self.assertIn("from shared.nexus_knowledge import NexusKnowledgeRAG", source)
        self.assertIn("nexus_knowledge = await _knowledge_rag.build_context", source)
        self.assertIn('"nexus_knowledge": nexus_knowledge', source)

    def test_na1_prefers_internal_knowledge(self) -> None:
        na1_file = ROOT / "agents" / "flynn" / "neuro" / "na1_cpf.py"
        source = na1_file.read_text(encoding="utf-8")
        self.assertIn("_resposta_conhecimento_nexus", source)
        self.assertIn("CONHECIMENTO INTERNO DO NEXUS (RAG)", source)
        self.assertIn("nexus_knowledge", source)

    def test_chunk_text_splits_large_content(self) -> None:
        text = "A" * 1500
        chunks = chunk_text(text, max_chars=500, overlap=50)
        self.assertGreaterEqual(len(chunks), 3)
        self.assertTrue(all(chunk for chunk in chunks))

    def test_should_index_path_filters_temp_files(self) -> None:
        docs_file = ROOT / "docs" / "ESTADO-TECNICO-ATUAL.md"
        cache_file = ROOT / "shared" / "__pycache__" / "ghost.py"
        self.assertTrue(should_index_path(docs_file))
        self.assertFalse(should_index_path(cache_file))


if __name__ == "__main__":
    unittest.main()
