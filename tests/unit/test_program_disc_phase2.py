"""Unit tests for Phase 2 program Disc baseline."""

from __future__ import annotations

import asyncio
from pathlib import Path
import tempfile
import unittest

import httpx
import yaml

from shared.disc import canonical_program_disc_path, ensure_program_disc, validate_program_disc


ROOT = Path(__file__).resolve().parents[2]


class ProgramDiscPhase2Test(unittest.TestCase):
    """Validate program Disc files and canonical persistence."""

    def test_program_disc_sources_exist_and_validate(self) -> None:
        programs = ["contador", "cronista", "arbitro", "tradutor", "pesquisador"]
        for program in programs:
            with self.subTest(program=program):
                disc_path = ROOT / "agents" / "system" / program / "disc.yaml"
                self.assertTrue(disc_path.exists(), msg=f"Missing disc.yaml for {program}")
                disc = yaml.safe_load(disc_path.read_text(encoding="utf-8"))
                validate_program_disc(disc)
                self.assertEqual(disc["agent"]["class"], "program")
                self.assertEqual(disc["agent"]["domain"], "system")
                self.assertEqual(disc["governance"]["official_operator"], "delphus")

    def test_ensure_program_disc_persists_to_canonical_vault_path(self) -> None:
        source_path = ROOT / "agents" / "system" / "contador" / "disc.yaml"
        disc = yaml.safe_load(source_path.read_text(encoding="utf-8"))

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
            persisted = asyncio.run(
                ensure_program_disc(
                    name="contador",
                    source_path=source_path,
                    disc=disc,
                    vault_base_path=vault_root,
                    qdrant_base_url="http://qdrant.test",
                    qdrant_transport=transport,
                )
            )
            target = canonical_program_disc_path("contador", vault_root)

            self.assertTrue(target.exists())
            self.assertEqual(yaml.safe_load(target.read_text(encoding="utf-8")), persisted)


if __name__ == "__main__":
    unittest.main()
