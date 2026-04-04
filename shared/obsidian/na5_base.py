"""
NA5 base com dupla persistência: Qdrant (busca semântica) + Obsidian (memória longa).
Importado pelos NA5 específicos de cada agente.
"""
import asyncio
import logging
import os
import uuid
import httpx
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct

logger = logging.getLogger(__name__)

VECTOR_SIZE = 4096
EMBED_MODEL = "mistral:7b"


def _persist_qdrant_sync(
    state: dict,
    qdrant_client: QdrantClient,
    collection_name: str,
    missao: str,
    resposta: str,
    legado_delta: float,
    encarnacao: int,
) -> None:
    """Persistência síncrona no Qdrant para execução em thread dedicada."""
    ensure_collection(qdrant_client, collection_name)
    vetor = embed(missao)
    ponto = PointStruct(
        id=str(uuid.uuid4()),
        vector=vetor,
        payload={
            "missao": missao,
            "resposta": resposta,
            "na_ativos": state.get("na_ativos", []),
            "legado_delta": legado_delta,
            "encarnacao": encarnacao,
        },
    )
    qdrant_client.upsert(collection_name=collection_name, points=[ponto])


def _get_ollama_url() -> str:
    return os.getenv("OLLAMA_HOST", "http://localhost:11434")


def embed(text: str) -> list[float]:
    """Gera embedding via Ollama (mistral:7b)."""
    try:
        r = httpx.post(
            f"{_get_ollama_url()}/api/embeddings",
            json={"model": EMBED_MODEL, "prompt": text},
            timeout=30.0,
        )
        r.raise_for_status()
        return r.json()["embedding"]
    except Exception as e:
        logger.warning(f"[NA5] Embedding falhou: {e}")
        return [0.0] * VECTOR_SIZE


def ensure_collection(client: QdrantClient, collection_name: str) -> None:
    existing = [c.name for c in client.get_collections().collections]
    if collection_name not in existing:
        client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=VECTOR_SIZE, distance=Distance.COSINE),
        )
        logger.info(f"[NA5] Coleção '{collection_name}' criada.")


async def retrieve(
    state: dict,
    qdrant_client: QdrantClient,
    collection_name: str,
) -> dict:
    """Recupera memórias semânticas do Qdrant."""
    missao = state.get("missao", "")
    memoria_recuperada = []
    try:
        ensure_collection(qdrant_client, collection_name)
        vetor = embed(missao)
        if any(v != 0.0 for v in vetor):
            resultados = qdrant_client.search(
                collection_name=collection_name,
                query_vector=vetor,
                limit=3,
                score_threshold=0.4,
            )
            for hit in resultados:
                memoria_recuperada.append({
                    "missao_anterior": hit.payload.get("missao", ""),
                    "resposta_anterior": hit.payload.get("resposta", ""),
                    "score": round(hit.score, 3),
                })
    except Exception as e:
        logger.warning(f"[NA5] Erro ao recuperar: {e}")

    state["memoria_recuperada"] = memoria_recuperada
    state["na_ativos"] = state.get("na_ativos", []) + ["na5"]
    return state


async def persist(
    state: dict,
    qdrant_client: QdrantClient,
    collection_name: str,
    agent_name: str,
    missao: str,
    resposta: str,
    legado_delta: float = 0.0,
    encarnacao: int = 1,
) -> None:
    """Persiste missão em Qdrant + Obsidian."""
    # 1. Qdrant — busca semântica futura
    try:
        await asyncio.to_thread(
            _persist_qdrant_sync,
            state,
            qdrant_client,
            collection_name,
            missao,
            resposta,
            legado_delta,
            encarnacao,
        )
    except Exception as e:
        logger.warning(f"[NA5] Qdrant persist falhou: {e}")

    # 2. Obsidian — memória de longo prazo legível
    try:
        from shared.obsidian.obsidian_writer import ObsidianWriter
        obs = ObsidianWriter()
        await obs.registrar_missao(
            nome=agent_name,
            missao=missao,
            resposta=resposta,
            na_ativos=state.get("na_ativos", []),
            legado_delta=legado_delta,
            encarnacao=encarnacao,
        )
        # Contribuição ao Egregor se legado positivo
        if legado_delta > 0:
            await obs.contribuir_egregor(
                nome=agent_name,
                conteudo=f"**Missão:** {missao[:150]}\n**Resposta:** {resposta[:200]}",
                tipo="missao",
            )
    except Exception as e:
        logger.warning(f"[NA5] Obsidian persist falhou: {e}")

    logger.info(f"[NA5] Missão persistida: Qdrant + Obsidian ({agent_name})")
