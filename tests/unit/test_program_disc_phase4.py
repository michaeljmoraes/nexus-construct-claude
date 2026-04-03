"""Unit tests for Phase 4 Disc indexing and audit."""

from __future__ import annotations

import asyncio
from pathlib import Path
import tempfile
import unittest

import httpx
import yaml

from shared.disc import (
    build_disc_compliance_report,
    build_disc_index_record,
    disc_document_hash,
    index_program_disc_snapshot,
    render_disc_compliance_report,
)


ROOT = Path(__file__).resolve().parents[2]


def _load_program_disc(name: str) -> dict:
    disc_path = ROOT / "agents" / "system" / name / "disc.yaml"
    return yaml.safe_load(disc_path.read_text(encoding="utf-8"))


class ProgramDiscPhase4Test(unittest.TestCase):
    """Validate Disc indexing payloads and audit reporting."""

    def test_index_record_contains_audit_payload(self) -> None:
        disc = _load_program_disc("contador")
        record = build_disc_index_record(name="contador", disc=disc)

        self.assertEqual(record["agent_name"], "contador")
        self.assertEqual(record["agent_class"], "program")
        self.assertEqual(record["domain"], "system")
        self.assertEqual(record["schema_version"], "1.0")
        self.assertEqual(record["operator"], "delphus")
        self.assertEqual(record["document_hash"], disc_document_hash(disc))
        self.assertIn("continuity", record)
        self.assertIn("observability", record)
        self.assertIn("runtime", record)

    def test_index_program_disc_snapshot_hits_qdrant_upsert(self) -> None:
        disc = _load_program_disc("contador")
        seen: list[tuple[str, str]] = []

        def handler(request: httpx.Request) -> httpx.Response:
            seen.append((request.method, request.url.path))
            if request.method == "GET" and request.url.path == "/collections/nexus_discs":
                return httpx.Response(404, json={"status": "not found"})
            if request.method == "PUT" and request.url.path == "/collections/nexus_discs":
                return httpx.Response(200, json={"result": "created"})
            if request.method == "PUT" and request.url.path == "/collections/nexus_discs/points":
                return httpx.Response(200, json={"result": {"status": "ok"}})
            return httpx.Response(500, json={"error": "unexpected request"})

        transport = httpx.MockTransport(handler)
        record = asyncio.run(
            index_program_disc_snapshot(
                name="contador",
                disc=disc,
                qdrant_base_url="http://qdrant.test",
                transport=transport,
            )
        )

        self.assertEqual(seen[0], ("GET", "/collections/nexus_discs"))
        self.assertEqual(seen[1], ("PUT", "/collections/nexus_discs"))
        self.assertEqual(seen[2], ("PUT", "/collections/nexus_discs/points"))
        self.assertEqual(record["agent_name"], "contador")
        self.assertEqual(record["document_hash"], disc_document_hash(disc))

    def test_compliance_report_covers_all_program_agents(self) -> None:
        program_names = ["contador", "cronista", "arbitro", "tradutor", "pesquisador"]
        records = [build_disc_index_record(name=name, disc=_load_program_disc(name)) for name in program_names]
        report = build_disc_compliance_report(records, expected_agents=program_names)
        markdown = render_disc_compliance_report(report)

        self.assertEqual(report["total_records"], 5)
        self.assertEqual(report["coverage_percent"], 100.0)
        self.assertEqual(report["missing_agents"], [])
        self.assertEqual(report["coverage_by_class"].get("program"), 5)
        self.assertEqual(report["coverage_by_domain"].get("system"), 5)
        self.assertIn("# Phase 4 Report", markdown)
        self.assertIn("contador", markdown)
        self.assertIn("pesquisador", markdown)


if __name__ == "__main__":
    unittest.main()