"""RAG interno canônico do Nexus.

Este módulo consolida a documentação do repositório em uma coleção Qdrant
local e fornece contexto recuperável para o Flynn antes de qualquer resposta.
A fonte primária é o conteúdo interno do Nexus: docs, discos, workflows e
registros textuais no Obsidian.
"""
from __future__ import annotations

import asyncio
import hashlib
import logging
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import httpx
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

logger = logging.getLogger(__name__)

DEFAULT_COLLECTION = "nexus_knowledge"
DEFAULT_EMBED_MODEL = os.getenv("NEXUS_KNOWLEDGE_EMBED_MODEL", "nomic-embed-text")
DEFAULT_MAX_CHARS = 1200
DEFAULT_OVERLAP = 180
DEFAULT_TOP_K = 5
IGNORED_PARTS = {".git", "__pycache__", "node_modules", "dist", "build", "reports", ".venv", "venv"}
TEXT_EXTENSIONS = {".md", ".txt", ".yaml", ".yml", ".json", ".py"}


@dataclass(slots=True)
class KnowledgeChunk:
    """Trecho indexável da base de conhecimento."""

    source_path: str
    title: str
    text: str
    kind: str
    chunk_index: int
    chunk_id: str


@dataclass(slots=True)
class KnowledgeHit:
    """Resultado de busca sobre a base canônica do Nexus."""

    source_path: str
    title: str
    text: str
    score: float
    kind: str


def chunk_text(text: str, max_chars: int = DEFAULT_MAX_CHARS, overlap: int = DEFAULT_OVERLAP) -> list[str]:
    """Divide texto longo em blocos sobrepostos e estáveis."""

    normalized = (text or "").strip()
    if not normalized:
        return []
    if len(normalized) <= max_chars:
        return [normalized]

    chunks: list[str] = []
    start = 0
    size = max(1, max_chars)
    overlap = max(0, min(overlap, size - 1))
    while start < len(normalized):
        end = min(len(normalized), start + size)
        piece = normalized[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(normalized):
            break
        start = max(end - overlap, start + 1)
    return chunks


def should_index_path(path: Path) -> bool:
    """Decide se um arquivo deve entrar no corpus de conhecimento do Nexus."""

    if not path.exists() or not path.is_file():
        return False
    if any(part in IGNORED_PARTS for part in path.parts):
        return False
    if path.suffix.lower() not in TEXT_EXTENSIONS:
        return False
    return True


class NexusKnowledgeRAG:
    """Indexador e recuperador do conhecimento interno do Nexus."""

    def __init__(
        self,
        collection_name: str = DEFAULT_COLLECTION,
        embed_model: str | None = None,
        root: Path | None = None,
        vault_path: str | None = None,
    ) -> None:
        self.collection_name = collection_name
        self.embed_model = embed_model or DEFAULT_EMBED_MODEL
        self.root = root or Path(__file__).resolve().parents[1]
        self.vault_path = Path(vault_path) if vault_path else self._default_vault_path()
        self.qdrant = QdrantClient(url=os.getenv("QDRANT_HOST", "http://localhost:6333"))
        self.ollama_url = os.getenv("OLLAMA_HOST", "http://host.docker.internal:11434")

    def _default_vault_path(self) -> Path:
        raw = os.getenv("OBSIDIAN_VAULT_PATH", "")
        if raw:
            return Path(raw)
        return self.root / "infra" / "obsidian"

    def _ollama_urls(self) -> list[str]:
        configured = os.getenv("OLLAMA_HOST", "").strip()
        candidates = [
            configured,
            "http://host.docker.internal:11434",
            "http://localhost:11434",
            "http://127.0.0.1:11434",
        ]
        return [candidate for candidate in dict.fromkeys(candidates) if candidate]

    def _source_paths(self) -> list[Path]:
        candidates = [
            self.root / "docs",
            self.root / "README.md",
            self.root / "SETUP-CHECKLIST.md",
            self.root / "agents" / "flynn" / "disc.yaml",
            self.root / "shared" / "nexus_workflows.py",
        ]
        paths: list[Path] = []
        for candidate in candidates:
            if candidate.is_dir():
                for item in candidate.rglob("*"):
                    if should_index_path(item):
                        paths.append(item)
                continue
            if should_index_path(candidate):
                paths.append(candidate)
        unique = sorted({path.resolve() for path in paths})
        return unique

    def _read_source_text(self, path: Path) -> tuple[str, str]:
        text = path.read_text(encoding="utf-8", errors="ignore")
        suffix = path.suffix.lower()
        if suffix == ".json":
            kind = "json"
        elif suffix in {".yaml", ".yml"}:
            kind = "yaml"
        elif suffix == ".py":
            kind = "code"
        else:
            kind = "markdown"
        return kind, text

    def _chunk_source(self, path: Path) -> list[KnowledgeChunk]:
        kind, text = self._read_source_text(path)
        chunks = chunk_text(text)
        title = path.stem.replace("_", " ").replace("-", " ").strip().title() or path.name
        items: list[KnowledgeChunk] = []
        for index, piece in enumerate(chunks):
            digest = hashlib.sha1(f"{path.as_posix()}::{index}::{piece}".encode("utf-8")).hexdigest()
            items.append(
                KnowledgeChunk(
                    source_path=path.as_posix(),
                    title=title,
                    text=piece,
                    kind=kind,
                    chunk_index=index,
                    chunk_id=digest,
                )
            )
        return items

    def _vector_size_hint(self) -> int:
        return len(self._embed_sync("nexus vector size probe"))

    def _ensure_collection(self, vector_size: int) -> None:
        collections = {item.name for item in self.qdrant.get_collections().collections}
        if self.collection_name in collections:
            return
        self.qdrant.create_collection(
            collection_name=self.collection_name,
            vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
        )
        logger.info("[NexusKnowledge] Coleção '%s' criada com vetor %s.", self.collection_name, vector_size)

    def _embed_sync(self, text: str) -> list[float]:
        last_error: Exception | None = None
        for ollama_url in self._ollama_urls():
            try:
                response = httpx.post(
                    f"{ollama_url}/api/embeddings",
                    json={"model": self.embed_model, "prompt": text},
                    timeout=45.0,
                )
                response.raise_for_status()
                embedding = response.json().get("embedding", [])
                if embedding:
                    self.ollama_url = ollama_url
                    return [float(value) for value in embedding]
            except Exception as exc:  # pragma: no cover - dependente do runtime local
                last_error = exc
                logger.warning("[NexusKnowledge] Falha ao gerar embedding via %s: %s", ollama_url, exc)
        if last_error:
            logger.warning("[NexusKnowledge] Nenhum endpoint Ollama respondeu para embeddings.")
        return []

    async def _embed(self, text: str) -> list[float]:
        return await asyncio.to_thread(self._embed_sync, text)

    async def index_corpus(self, mirror_to_obsidian: bool = True) -> dict[str, int]:
        """Indexa toda a documentação canônica do Nexus."""

        source_paths = self._source_paths()
        chunks: list[KnowledgeChunk] = []
        for path in source_paths:
            chunks.extend(self._chunk_source(path))

        if not chunks:
            return {"arquivos": 0, "trechos": 0, "upserts": 0}

        if mirror_to_obsidian:
            await self._mirror_to_obsidian(chunks)

        sample_vector = await self._embed(chunks[0].text)
        if not sample_vector:
            raise RuntimeError("Não foi possível gerar embedding para a base de conhecimento do Nexus.")
        self._ensure_collection(len(sample_vector))

        points: list[PointStruct] = []
        for chunk in chunks:
            vector = await self._embed(chunk.text)
            if not vector:
                continue
            payload = {
                "source_path": chunk.source_path,
                "title": chunk.title,
                "kind": chunk.kind,
                "chunk_index": chunk.chunk_index,
                "text": chunk.text,
                "chunk_id": chunk.chunk_id,
            }
            points.append(PointStruct(id=chunk.chunk_id, vector=vector, payload=payload))

        if points:
            await asyncio.to_thread(self.qdrant.upsert, collection_name=self.collection_name, points=points)

        logger.info(
            "[NexusKnowledge] Corpus indexado | arquivos=%s trechos=%s upserts=%s",
            len(source_paths),
            len(chunks),
            len(points),
        )
        return {"arquivos": len(source_paths), "trechos": len(chunks), "upserts": len(points)}

    async def _mirror_to_obsidian(self, chunks: list[KnowledgeChunk]) -> None:
        """Espelha a documentação indexada para o vault do Obsidian."""

        try:
            from shared.obsidian.obsidian_writer import ObsidianWriter
        except Exception as exc:  # pragma: no cover - dependente do runtime local
            logger.warning("[NexusKnowledge] ObsidianWriter indisponível: %s", exc)
            return

        writer = ObsidianWriter(vault_path=str(self.vault_path))
        by_source: dict[str, list[KnowledgeChunk]] = {}
        for chunk in chunks:
            by_source.setdefault(chunk.source_path, []).append(chunk)

        for source_path, source_chunks in by_source.items():
            source = Path(source_path)
            relative = self._obsidian_relative_path(source)
            original_text = source.read_text(encoding="utf-8", errors="ignore")
            frontmatter = {
                "origem": source.as_posix(),
                "tipo": source.suffix.lstrip(".") or "texto",
                "indexado_em": "nexus_knowledge",
            }
            if source.suffix.lower() in {".md", ".txt"}:
                content = original_text
            else:
                content = f"# Fonte: {source.as_posix()}\n\n```{source.suffix.lstrip('.')}\n{original_text}\n```"
            await writer.write(relative, content, frontmatter=frontmatter)

            index_note = self.vault_path / "biblioteca" / "nexus" / "index.md"
            index_note.parent.mkdir(parents=True, exist_ok=True)
            entrada = (
                f"\n- [{source.name}]({relative.replace(os.sep, '/')}) "
                f"| trechos={len(source_chunks)} | tipo={source.suffix.lstrip('.') or 'texto'}"
            )
            if not index_note.exists():
                index_note.write_text("# Índice da documentação do Nexus\n", encoding="utf-8")
            with index_note.open("a", encoding="utf-8") as handle:
                handle.write(entrada)

    def _obsidian_relative_path(self, source: Path) -> str:
        relative = source.relative_to(self.root)
        return (Path("biblioteca") / "nexus_docs" / relative).with_suffix(relative.suffix + ".md").as_posix()

    async def search(self, query: str, limit: int = DEFAULT_TOP_K) -> list[KnowledgeHit]:
        """Busca semântica no corpus canônico do Nexus."""

        query = (query or "").strip()
        if not query:
            return []

        try:
            vector = await self._embed(query)
            if not vector:
                return []
            collections = {item.name for item in self.qdrant.get_collections().collections}
            if self.collection_name not in collections:
                return []
            hits = await asyncio.to_thread(
                self.qdrant.search,
                collection_name=self.collection_name,
                query_vector=vector,
                limit=limit,
                with_payload=True,
            )
        except Exception as exc:  # pragma: no cover - dependente do runtime local
            logger.warning("[NexusKnowledge] Busca semântica falhou: %s", exc)
            hits = []

        resultados: list[KnowledgeHit] = []
        for hit in hits:
            payload = hit.payload or {}
            resultados.append(
                KnowledgeHit(
                    source_path=str(payload.get("source_path", "")),
                    title=str(payload.get("title", "")),
                    text=str(payload.get("text", "")),
                    score=float(hit.score or 0.0),
                    kind=str(payload.get("kind", "")),
                )
            )
        return resultados

    async def build_context(self, query: str, limit: int = DEFAULT_TOP_K) -> dict[str, object]:
        """Constrói contexto recuperado para o Flynn responder primeiro com base interna."""

        hits = await self.search(query, limit=limit)
        if not hits:
            hits = await self._fallback_text_search(query, limit=limit)

        summary = self._summarize_hits(hits, query)
        context_block = self._format_context(hits)
        sources = [
            {
                "source_path": hit.source_path,
                "title": hit.title,
                "score": hit.score,
                "kind": hit.kind,
            }
            for hit in hits
        ]
        return {
            "query": query,
            "summary": summary,
            "context_block": context_block,
            "sources": sources,
            "found": bool(hits),
        }

    async def _fallback_text_search(self, query: str, limit: int = DEFAULT_TOP_K) -> list[KnowledgeHit]:
        """Busca textual direta nos arquivos quando Qdrant ainda não estiver pronto."""

        query_normalized = query.lower().strip()
        if not query_normalized:
            return []

        candidatos = self._source_paths()
        encontrados: list[KnowledgeHit] = []
        for path in candidatos:
            try:
                _, text = self._read_source_text(path)
            except Exception:
                continue
            lower = text.lower()
            if query_normalized not in lower and not any(token in lower for token in query_normalized.split()[:2]):
                continue
            title = path.stem.replace("_", " ").replace("-", " ").strip().title() or path.name
            encontrados.append(
                KnowledgeHit(
                    source_path=path.as_posix(),
                    title=title,
                    text=text[:1000],
                    score=0.5,
                    kind=path.suffix.lstrip(".") or "texto",
                )
            )
            if len(encontrados) >= limit:
                break
        return encontrados

    def _summarize_hits(self, hits: list[KnowledgeHit], query: str) -> str:
        if not hits:
            return f"Nenhum trecho interno do Nexus foi encontrado para: {query.strip() or 'consulta vazia'}."
        top = hits[0]
        fontes = ", ".join(Path(hit.source_path).name for hit in hits[:3] if hit.source_path)
        trecho = top.text.replace("\n", " ").strip()
        trecho = trecho[:380].rstrip()
        return f"Base interna do Nexus indica: {trecho}. Fontes principais: {fontes}."

    def _format_context(self, hits: list[KnowledgeHit]) -> str:
        if not hits:
            return ""
        blocos = []
        for hit in hits:
            origem = Path(hit.source_path).as_posix()
            snippet = hit.text.replace("\n", " ").strip()[:500]
            blocos.append(f"- Fonte: {origem} | score={hit.score:.3f} | trecho: {snippet}")
        return "\n".join(blocos)


__all__ = [
    "KnowledgeChunk",
    "KnowledgeHit",
    "NexusKnowledgeRAG",
    "chunk_text",
    "should_index_path",
]
