"""
NA5 - Arquivista de Story.
Dupla persistência: Qdrant (busca semântica) + Obsidian (memória longa legível).
"""
import logging
import os
import sys
from pathlib import Path

_here = Path(__file__).resolve()
_root = next(p for p in [_here, *_here.parents] if (p / "shared").exists())
sys.path.insert(0, str(_root))

from shared.obsidian.na5_base import embed, ensure_collection, retrieve as _retrieve, persist as _persist  # noqa

logger = logging.getLogger(__name__)

COLLECTION_NAME = "akashico_story"
AGENT_NAME = "story"


def ensure_collection(client) -> None:
    from shared.obsidian.na5_base import ensure_collection as _ec
    _ec(client, COLLECTION_NAME)


async def retrieve(state: dict, qdrant_client) -> dict:
    return await _retrieve(state, qdrant_client, COLLECTION_NAME)


async def persist(state, qdrant_client, missao: str, resposta: str, legado_delta: float = 0.0) -> None:
    encarnacao = state.get("ciclos_restantes", 1000)  # proxy for encarnacao tracking
    await _persist(state, qdrant_client, COLLECTION_NAME, AGENT_NAME, missao, resposta, legado_delta)
