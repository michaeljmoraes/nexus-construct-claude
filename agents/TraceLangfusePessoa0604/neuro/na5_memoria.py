"""
NA5 - Arquivista de TraceLangfusePessoa0604.
Dupla persistência: Qdrant (busca semântica) + Obsidian (memória longa legível).
"""
import logging
import sys
from pathlib import Path

# Resolve project root para importar shared
_here = Path(__file__).resolve()
for _p in _here.parents:
    if (_p / "shared").exists():
        sys.path.insert(0, str(_p))
        break

from shared.obsidian.na5_base import embed, ensure_collection as _ec, retrieve as _retrieve, persist as _persist  # noqa

logger = logging.getLogger(__name__)

COLLECTION_NAME = "akashico_TraceLangfusePessoa0604"
AGENT_NAME = "TraceLangfusePessoa0604"


def ensure_collection(client) -> None:
    _ec(client, COLLECTION_NAME)


async def retrieve(state: dict, qdrant_client) -> dict:
    return await _retrieve(state, qdrant_client, COLLECTION_NAME)


async def persist(state, qdrant_client, missao: str, resposta: str, legado_delta: float = 0.0) -> None:
    await _persist(state, qdrant_client, COLLECTION_NAME, AGENT_NAME, missao, resposta, legado_delta)