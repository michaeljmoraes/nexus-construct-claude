"""
NA5 - Arquivista do Deus Ex Machina.
Dupla persistência: Qdrant (busca semântica) + Obsidian (memória longa legível).
"""
import logging
import sys
from pathlib import Path

_here = Path(__file__).resolve()
_root = next(p for p in [_here, *_here.parents] if (p / "shared").exists())
sys.path.insert(0, str(_root))

from shared.obsidian.na5_base import embed, ensure_collection as _ec, retrieve as _retrieve, persist as _persist  # noqa

logger = logging.getLogger(__name__)

COLLECTION_NAME = "akashico_deus_ex_machina"
AGENT_NAME = "deus_ex_machina"


def ensure_collection(client) -> None:
    _ec(client, COLLECTION_NAME)


async def retrieve(state: dict, qdrant_client) -> dict:
    return await _retrieve(state, qdrant_client, COLLECTION_NAME)


async def persist(state, qdrant_client, missao: str, resposta: str, legado_delta: float = 0.0) -> None:
    await _persist(state, qdrant_client, COLLECTION_NAME, AGENT_NAME, missao, resposta, legado_delta)
