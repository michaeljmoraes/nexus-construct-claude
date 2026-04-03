"""Canonical Disc schema helpers for Nexus."""

from __future__ import annotations

from typing import Any


DISC_SCHEMA_VERSION = "1.0"


def build_program_disc(
    *,
    name: str,
    porta: int,
    proposito: str,
    modelo: str,
    governado_por: str,
    descricao: str,
) -> dict[str, Any]:
    """Build a minimal canonical Disc for a system program agent."""
    return {
        "schema_version": DISC_SCHEMA_VERSION,
        "agent": {
            "name": name,
            "class": "program",
            "domain": "system",
        },
        "identity": {
            "archetype": descricao,
            "role": descricao,
            "operational_signature": f"program-{name}:{porta}",
        },
        "purpose": {
            "base": proposito,
            "current_focus": proposito,
            "limits": [
                "no banking-account operations",
                "no hidden side effects",
                "respect explicit API contract",
            ],
        },
        "governance": {
            "official_operator": "delphus",
            "governed_by": governado_por,
            "active_policies": [
                "labels-first",
                "vault-first",
                "no hidden side effects",
            ],
        },
        "capabilities": {
            "accepted_inputs": ["http-json"],
            "expected_outputs": ["json"],
            "allowed_actions": ["health", "metricas"],
            "forbidden_actions": [
                "banking",
                "financial transactions",
                "filesystem outside vault",
            ],
        },
        "continuity": {
            "state": "active",
            "recurrences": 0,
            "next_review": "startup",
        },
        "observability": {
            "last_cycle": None,
            "health": "unknown",
            "alerts": [],
        },
        "runtime": {
            "name": name,
            "type": "programa_sistema",
            "port": porta,
            "model": modelo,
            "restart": "always",
        },
    }


def validate_program_disc(disc: dict[str, Any]) -> None:
    """Validate the minimum Disc contract for a system program."""
    required_top_level = {
        "schema_version",
        "agent",
        "identity",
        "purpose",
        "governance",
        "capabilities",
        "continuity",
        "observability",
        "runtime",
    }
    missing = sorted(required_top_level.difference(disc))
    if missing:
        raise ValueError(f"Disc incompleto: faltando {', '.join(missing)}")

    agent = disc["agent"]
    if agent.get("class") != "program":
        raise ValueError("Disc inválido: agent.class deve ser 'program'")
    if agent.get("domain") != "system":
        raise ValueError("Disc inválido: agent.domain deve ser 'system'")

    governance = disc["governance"]
    if governance.get("official_operator") != "delphus":
        raise ValueError("Disc inválido: governance.official_operator deve ser 'delphus'")

    runtime = disc["runtime"]
    if runtime.get("restart") != "always":
        raise ValueError("Disc inválido: runtime.restart deve ser 'always'")
