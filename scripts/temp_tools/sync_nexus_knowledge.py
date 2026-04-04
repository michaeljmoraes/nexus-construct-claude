"""Sincroniza a documentação do Nexus para o índice RAG interno.

Uso:
    python scripts/temp_tools/sync_nexus_knowledge.py
"""
from __future__ import annotations

import argparse
import asyncio
import logging
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from shared.nexus_knowledge import NexusKnowledgeRAG

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
logger = logging.getLogger("sync_nexus_knowledge")


async def _main(mirror_to_obsidian: bool) -> int:
    rag = NexusKnowledgeRAG()
    resultado = await rag.index_corpus(mirror_to_obsidian=mirror_to_obsidian)
    logger.info("Sincronização concluída: %s", resultado)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Sincroniza o corpus interno do Nexus para Qdrant e Obsidian.")
    parser.add_argument(
        "--no-mirror",
        action="store_true",
        help="Não espelhar os documentos para o vault do Obsidian.",
    )
    args = parser.parse_args()
    return asyncio.run(_main(mirror_to_obsidian=not args.no_mirror))


if __name__ == "__main__":
    raise SystemExit(main())
