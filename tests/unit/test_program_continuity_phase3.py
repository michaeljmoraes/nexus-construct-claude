"""Unit tests for Phase 3 program continuity (NA9-lite)."""

from __future__ import annotations

import asyncio
from pathlib import Path
import tempfile
import unittest

import httpx
import yaml

from shared.disc import advance_program_continuity, canonical_program_disc_path, persist_program_disc_snapshot


ROOT = Path(__file__).resolve().parents[2]


class ProgramContinuityPhase3Test(unittest.TestCase):
    """Validate recurrence detection and canonical continuity persistence."""

    def test_recurrence_detection_updates_next_review_signal(self) -> None:
        source_path = ROOT / "agents" / "system" / "contador" / "disc.yaml"
        disc = yaml.safe_load(source_path.read_text(encoding="utf-8"))

        first = advance_program_continuity(disc, endpoint="/health", status_code=200, recurrence_threshold=2)
        self.assertEqual(first["continuity"]["recurrences"], 0)
        self.assertEqual(first["continuity"]["next_review"], "startup")
        self.assertFalse(first["continuity"]["recurrence_detected"])

        second = advance_program_continuity(first, endpoint="/health", status_code=200, recurrence_threshold=2)
        self.assertEqual(second["continuity"]["recurrences"], 1)
        self.assertEqual(second["continuity"]["next_review"], "monitoring")
        self.assertTrue(second["continuity"]["recurrence_detected"])

        third = advance_program_continuity(second, endpoint="/health", status_code=200, recurrence_threshold=2)
        self.assertEqual(third["continuity"]["recurrences"], 2)
        self.assertEqual(third["continuity"]["next_review"], "review")
        self.assertTrue(third["continuity"]["recurrence_detected"])

    def test_continuity_snapshot_persists_to_canonical_vault_path(self) -> None:
        source_path = ROOT / "agents" / "system" / "contador" / "disc.yaml"
        disc = yaml.safe_load(source_path.read_text(encoding="utf-8"))
        updated = advance_program_continuity(disc, endpoint="/metricas", status_code=200)

        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET" and request.url.path == "/collections/nexus_discs":
                return httpx.Response(404, json={"status": "not found"})
            if request.method == "PUT" and request.url.path == "/collections/nexus_discs":
                return httpx.Response(200, json={"result": "created"})
            if request.method == "PUT" and request.url.path == "/collections/nexus_discs/points":
                return httpx.Response(200, json={"result": {"status": "ok"}})
            return httpx.Response(500, json={"error": "unexpected request"})

        transport = httpx.MockTransport(handler)

        with tempfile.TemporaryDirectory() as tmp_dir:
            vault_root = Path(tmp_dir)
            target = canonical_program_disc_path("contador", vault_root)

            asyncio.run(
                persist_program_disc_snapshot(
                    name="contador",
                    disc=updated,
                    vault_base_path=vault_root,
                    qdrant_base_url="http://qdrant.test",
                    qdrant_transport=transport,
                )
            )

            self.assertTrue(target.exists())
            persisted = yaml.safe_load(target.read_text(encoding="utf-8"))
            self.assertEqual(persisted["continuity"]["last_event"], "/metricas")
            self.assertEqual(persisted["continuity"]["state"], "active")
            self.assertEqual(persisted["observability"]["last_endpoint"], "/metricas")


if __name__ == "__main__":
    unittest.main()