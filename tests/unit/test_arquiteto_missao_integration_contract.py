"""Integration-contract tests for Arquiteto mission/task audit endpoints."""
from __future__ import annotations

import importlib.util
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
API_PATH = ROOT / "agents" / "cosmology" / "arquiteto" / "api.py"


class _DummyCPF:
    async def executar(self, descricao: str, **kwargs):
        return {
            "resposta": f"ok:{descricao[:24]}",
            "na_ativos": ["na1", "na6"],
            "tokens_cpf": 7,
            "token_usage": {
                "prompt_tokens": 4,
                "completion_tokens": 3,
                "total_tokens": 7,
            },
        }


async def _noop_async(*args, **kwargs):
    return None


async def _noop_update_disc(current_focus: str, initiative: str = "", contexto: str = ""):
    return {
        "purpose": {
            "current_focus": current_focus,
            "initiative": initiative,
            "context": contexto,
        }
    }


class ArquitetoMissaoIntegrationContractTest(unittest.IsolatedAsyncioTestCase):
    """Validate Arquiteto mission dispatch and task audit contracts end-to-end at function level."""

    @classmethod
    def setUpClass(cls) -> None:
        spec = importlib.util.spec_from_file_location("arquiteto_api_contract", API_PATH)
        if spec is None or spec.loader is None:
            raise RuntimeError("Unable to load Arquiteto API")
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        cls.module = module

    async def asyncSetUp(self) -> None:
        self.module._missao_seq = 0
        self.module._missoes_async = {}
        self.module._tarefas_estado = {}
        self.module._ultima_execucao = {}
        self.module.disc_proposito = self.module._default_disc_proposito()
        self.module.cpf_instance = _DummyCPF()

    @staticmethod
    def _body(response) -> dict:
        return json.loads(response.body.decode("utf-8"))

    async def test_async_dispatch_accepts_legacy_executar_async_and_tracks_task(self) -> None:
        with patch.object(self.module, "_atualizar_disc_work", _noop_async), patch.object(
            self.module,
            "_atualizar_disc_proposito",
            _noop_update_disc,
        ):
            req = self.module.MissaoRequest(
                descricao="validar dispatch async",
                executar_async=True,
                requested_by="delphus",
                owned_by="arquiteto",
            )
            resp = await self.module.receber_missao(req)
            payload = self._body(resp)

            self.assertEqual(resp.status_code, 202)
            self.assertEqual(payload["status"], "aceita")
            self.assertEqual(payload["modo_execucao"], "async")
            missao_id = payload["missao_id"]

            status_resp = await self.module.status_missao(missao_id)
            status_payload = self._body(status_resp)
            self.assertEqual(status_payload["status"], "na_fila")

            task_resp = await self.module.status_tarefa(missao_id)
            task_payload = self._body(task_resp)
            self.assertEqual(task_payload["task_id"], missao_id)
            self.assertEqual(task_payload["status"], "in_progress")

    async def test_sync_dispatch_populates_ultima_execucao_with_task_metrics(self) -> None:
        with patch.object(self.module, "_atualizar_disc_work", _noop_async), patch.object(
            self.module,
            "_atualizar_disc_proposito",
            _noop_update_disc,
        ):
            req = self.module.MissaoRequest(
                descricao="validar execucao sync",
                executar_async=False,
                requested_by="delphus",
                owned_by="arquiteto",
            )
            resp = await self.module.receber_missao(req)
            payload = self._body(resp)

            self.assertEqual(resp.status_code, 200)
            self.assertEqual(payload["status"], "sucesso")
            self.assertEqual(payload["modo_execucao"], "sync")

            ultima_resp = await self.module.ultima_execucao()
            ultima_payload = self._body(ultima_resp)
            self.assertIn("task_metrics", ultima_payload)
            self.assertIn("total", ultima_payload["task_metrics"])
            self.assertIn("by_status", ultima_payload["task_metrics"])

            task_id = payload["task_context"]["task_id"]
            task_resp = await self.module.status_tarefa(task_id)
            task_payload = self._body(task_resp)
            self.assertEqual(task_payload["status"], "completed")


if __name__ == "__main__":
    unittest.main()
