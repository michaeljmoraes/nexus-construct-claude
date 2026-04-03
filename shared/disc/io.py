"""I/O helpers for canonical Disc persistence."""

from __future__ import annotations

import asyncio
import logging
import os
from pathlib import Path
from typing import Any

import yaml

from .indexer import index_program_disc_snapshot
from .schema import build_program_disc, validate_program_disc

logger = logging.getLogger(__name__)


def project_root() -> Path:
    """Locate the repository root."""
    here = Path(__file__).resolve()
    for parent in [here.parent, *here.parents]:
        if (parent / "agents").exists() and (parent / "infra").exists():
            return parent
    return here.parents[2]


def vault_root() -> Path:
    """Return the canonical Obsidian vault root."""
    raw = os.getenv("OBSIDIAN_VAULT_PATH", "")
    if raw:
        return Path(raw)
    return project_root() / "infra" / "obsidian"


def canonical_program_disc_path(name: str, base_path: Path | None = None) -> Path:
    """Return the canonical Vault path for a program Disc."""
    root = base_path or vault_root()
    return root / "agents" / "program" / name / "disc.yaml"


def load_yaml_disc(path: Path) -> dict[str, Any]:
    """Load a YAML Disc file from disk."""
    if not path.exists():
        return {}
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return data or {}


def dump_yaml_disc(disc: dict[str, Any]) -> str:
    """Serialize a Disc to YAML."""
    return yaml.safe_dump(disc, allow_unicode=True, sort_keys=False).rstrip() + "\n"


def _write_if_changed(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_text(encoding="utf-8") == content:
        return
    path.write_text(content, encoding="utf-8")


async def ensure_program_disc(
    *,
    name: str,
    source_path: Path,
    disc: dict[str, Any] | None = None,
    vault_base_path: Path | None = None,
    qdrant_base_url: str | None = None,
    qdrant_collection_name: str | None = None,
    qdrant_transport: Any | None = None,
) -> dict[str, Any]:
    """Ensure a program Disc exists in source and canonical Vault paths."""
    loaded = disc or load_yaml_disc(source_path)
    if not loaded:
        raise ValueError(f"Disc fonte ausente para {name}: {source_path}")

    validate_program_disc(loaded)
    serialized = dump_yaml_disc(loaded)
    canonical_path = canonical_program_disc_path(name, vault_base_path)

    await asyncio.to_thread(_write_if_changed, source_path, serialized)
    await asyncio.to_thread(_write_if_changed, canonical_path, serialized)

    try:
        await index_program_disc_snapshot(
            name=name,
            disc=loaded,
            source_path=source_path,
            qdrant_base_url=qdrant_base_url,
            collection_name=qdrant_collection_name,
            transport=qdrant_transport,
        )
    except Exception as exc:
        logger.warning("[Disc] %s indexação falhou: %s", name, exc)

    logger.info("[Disc] %s persisted at %s", name, canonical_path)
    return loaded


async def persist_program_disc_snapshot(
    *,
    name: str,
    disc: dict[str, Any],
    vault_base_path: Path | None = None,
    qdrant_base_url: str | None = None,
    qdrant_collection_name: str | None = None,
    qdrant_transport: Any | None = None,
) -> Path:
    """Persist a runtime Disc snapshot only to the canonical Vault path."""
    validate_program_disc(disc)
    canonical_path = canonical_program_disc_path(name, vault_base_path)
    serialized = dump_yaml_disc(disc)

    await asyncio.to_thread(_write_if_changed, canonical_path, serialized)

    try:
        await index_program_disc_snapshot(
            name=name,
            disc=disc,
            qdrant_base_url=qdrant_base_url,
            collection_name=qdrant_collection_name,
            transport=qdrant_transport,
        )
    except Exception as exc:
        logger.warning("[Disc] %s indexação falhou: %s", name, exc)

    logger.info("[Disc] %s snapshot persisted at %s", name, canonical_path)
    return canonical_path


def default_program_disc(
    *,
    name: str,
    porta: int,
    proposito: str,
    modelo: str,
    governado_por: str,
    descricao: str,
) -> dict[str, Any]:
    """Build the default canonical Disc for a system program."""
    return build_program_disc(
        name=name,
        porta=porta,
        proposito=proposito,
        modelo=modelo,
        governado_por=governado_por,
        descricao=descricao,
    )
