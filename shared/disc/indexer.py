"""Qdrant indexing helpers for Disc snapshots and compliance reports."""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import os
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable
from uuid import NAMESPACE_URL, uuid5

import httpx

from .schema import validate_program_disc

logger = logging.getLogger(__name__)

DEFAULT_QDRANT_COLLECTION = "nexus_discs"
DEFAULT_QDRANT_BASE_URL = "http://qdrant:6333"


def _utc_now_iso() -> str:
    """Return the current UTC timestamp in ISO format."""
    return datetime.now(timezone.utc).isoformat()


def canonical_disc_document(disc: dict[str, Any]) -> str:
    """Return a deterministic JSON representation used for hashing."""
    return json.dumps(disc, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def disc_document_hash(disc: dict[str, Any]) -> str:
    """Compute the document hash for a Disc snapshot."""
    validate_program_disc(disc)
    return hashlib.sha256(canonical_disc_document(disc).encode("utf-8")).hexdigest()


def build_disc_index_record(
    *,
    name: str,
    disc: dict[str, Any],
    source_path: Path | None = None,
    updated_at: str | None = None,
) -> dict[str, Any]:
    """Build the canonical payload stored in Qdrant for a Disc snapshot."""
    validate_program_disc(disc)
    document_hash = disc_document_hash(disc)
    effective_updated_at = (
        updated_at
        or disc.get("observability", {}).get("last_cycle")
        or _utc_now_iso()
    )
    runtime = disc.get("runtime", {})
    governance = disc.get("governance", {})
    identity = disc.get("identity", {})
    agent = disc.get("agent", {})

    record = {
        "point_id": str(uuid5(NAMESPACE_URL, f"nexus-disc:{name}:{document_hash}:{effective_updated_at}")),
        "agent_name": name,
        "agent_class": agent.get("class"),
        "domain": agent.get("domain"),
        "schema_version": disc.get("schema_version"),
        "operator": governance.get("official_operator"),
        "updated_at": effective_updated_at,
        "document_hash": document_hash,
        "source_path": str(source_path) if source_path is not None else None,
        "identity": identity,
        "purpose": disc.get("purpose", {}),
        "capabilities": disc.get("capabilities", {}),
        "continuity": disc.get("continuity", {}),
        "observability": disc.get("observability", {}),
        "runtime": runtime,
    }
    return record


def build_disc_compliance_report(
    records: Iterable[dict[str, Any]],
    *,
    expected_agents: Iterable[str] | None = None,
) -> dict[str, Any]:
    """Summarize indexed Disc coverage for audit purposes."""
    record_list = list(records)
    agents = [record.get("agent_name") for record in record_list]
    classes = [record.get("agent_class") for record in record_list]
    domains = [record.get("domain") for record in record_list]
    schemas = [record.get("schema_version") for record in record_list]
    operators = [record.get("operator") for record in record_list]

    latest_by_agent: dict[str, dict[str, Any]] = {}
    for record in record_list:
        agent_name = record.get("agent_name")
        if not agent_name:
            continue
        previous = latest_by_agent.get(agent_name)
        if previous is None or str(record.get("updated_at", "")) >= str(previous.get("updated_at", "")):
            latest_by_agent[agent_name] = record

    expected = sorted(set(expected_agents or []))
    observed = sorted({agent for agent in agents if agent})
    missing = sorted(set(expected).difference(observed)) if expected else []

    return {
        "generated_at": _utc_now_iso(),
        "collection": DEFAULT_QDRANT_COLLECTION,
        "total_records": len(record_list),
        "unique_agents": observed,
        "coverage_percent": round((len(observed) / len(expected) * 100) if expected else 100.0, 2),
        "missing_agents": missing,
        "coverage_by_class": dict(Counter(cls for cls in classes if cls)),
        "coverage_by_domain": dict(Counter(domain for domain in domains if domain)),
        "schema_versions": sorted({schema for schema in schemas if schema}),
        "operators": sorted({operator for operator in operators if operator}),
        "latest_by_agent": latest_by_agent,
    }


def render_disc_compliance_report(report: dict[str, Any]) -> str:
    """Render a compact markdown report for human review."""
    lines = [
        "# Phase 4 Report — Disc Indexing and Audit",
        "",
        f"Generated at: {report.get('generated_at', 'unknown')}",
        f"Collection: {report.get('collection', DEFAULT_QDRANT_COLLECTION)}",
        f"Total records: {report.get('total_records', 0)}",
        f"Unique agents: {', '.join(report.get('unique_agents', [])) or 'none'}",
        f"Coverage percent: {report.get('coverage_percent', 0)}%",
        f"Missing agents: {', '.join(report.get('missing_agents', [])) or 'none'}",
        "",
        "## Coverage by class",
    ]
    for label, value in sorted(report.get("coverage_by_class", {}).items()):
        lines.append(f"- {label}: {value}")

    lines.extend(["", "## Coverage by domain"])
    for label, value in sorted(report.get("coverage_by_domain", {}).items()):
        lines.append(f"- {label}: {value}")

    lines.extend(["", "## Schema versions"])
    for version in report.get("schema_versions", []):
        lines.append(f"- {version}")

    lines.extend(["", "## Operators"])
    for operator in report.get("operators", []):
        lines.append(f"- {operator}")

    return "\n".join(lines).rstrip() + "\n"


async def ensure_qdrant_collection(
    *,
    client: httpx.AsyncClient,
    collection_name: str,
) -> None:
    """Ensure the Qdrant collection used for Disc indexing exists."""
    response = await client.get(f"/collections/{collection_name}")
    if response.status_code == 404:
        create_response = await client.put(
            f"/collections/{collection_name}",
            json={"vectors": {"size": 1, "distance": "Cosine"}},
        )
        create_response.raise_for_status()
        return

    response.raise_for_status()


async def index_program_disc_snapshot(
    *,
    name: str,
    disc: dict[str, Any],
    source_path: Path | None = None,
    qdrant_base_url: str | None = None,
    collection_name: str | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
) -> dict[str, Any]:
    """Index a Disc snapshot in Qdrant using a payload-first collection."""
    base_url = (qdrant_base_url or os.getenv("QDRANT_HOST", DEFAULT_QDRANT_BASE_URL)).rstrip("/")
    target_collection = collection_name or os.getenv("QDRANT_DISC_COLLECTION", DEFAULT_QDRANT_COLLECTION)
    record = build_disc_index_record(name=name, disc=disc, source_path=source_path)

    async with httpx.AsyncClient(base_url=base_url, transport=transport, timeout=10) as client:
        await ensure_qdrant_collection(client=client, collection_name=target_collection)
        response = await client.put(
            f"/collections/{target_collection}/points?wait=true",
            json={
                "points": [
                    {
                        "id": record["point_id"],
                        "vector": [0.0],
                        "payload": record,
                    }
                ]
            },
        )
        response.raise_for_status()

    logger.info("[Disc] %s indexed in %s/%s", name, base_url, target_collection)
    return record
