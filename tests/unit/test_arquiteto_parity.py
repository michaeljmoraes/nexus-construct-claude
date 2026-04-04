"""Unit tests for Arquiteto parity and regression safeguards."""
from __future__ import annotations

import asyncio
import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

import yaml


ROOT = Path(__file__).resolve().parents[2]
API_PATH = ROOT / "agents" / "cosmology" / "arquiteto" / "api.py"
PLAYBOOK_PATH = ROOT / "agents" / "cosmology" / "arquiteto" / "operational_playbook.yaml"


class ArquitetoParityTest(unittest.IsolatedAsyncioTestCase):
    """Guard classification, model resolution and telemetry for Arquiteto."""

    @classmethod
    def setUpClass(cls) -> None:
        spec = importlib.util.spec_from_file_location("arquiteto_api_parity", API_PATH)
        if spec is None or spec.loader is None:
            raise RuntimeError("Unable to load Arquiteto API")
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        cls.module = module

    def test_classifies_creation_and_matches_workflow(self) -> None:
        classificacao = self.module._classificar_intencao(  # type: ignore[attr-defined]
            "AgenteTesteMatematica",
            "Criar um novo agente teste de matematica",
            "Teste de regressao do fluxo de criação",
        )

        slugs = [item["workflow"]["slug"] for item in classificacao.workflow_candidates]
        self.assertEqual(classificacao.mission_class, "construcao")
        self.assertIn("agent_birth_materialization", slugs)
        reason_text = " ".join(classificacao.reason_codes).lower()
        self.assertTrue(
            "intent_creation" in reason_text or "criação" in reason_text or "creacao" in reason_text,
            reason_text,
        )

    def test_model_resolution_maps_local_aliases(self) -> None:
        self.assertEqual(self.module._modelo_para_qi("baixo"), "phi3:mini")
        self.assertEqual(self.module._modelo_para_qi("medio"), "mistral:7b")
        self.assertEqual(self.module._resolver_modelo_local("deepseek-coder-local"), "deepseek-coder:6.7b")

    def test_hybrid_routing_prefers_deterministic_executor_mode(self) -> None:
        classificacao = self.module.MissionClassification(
            mission_class="observabilidade",
            workflow_class="monitoramento",
            confidence=0.92,
            score=9,
            required_neurons=["na7", "na2", "na1"],
            effective_neurons=["na7", "na2", "na1"],
            fast_path=True,
            reason_codes=["workflow_match:health_monitoring"],
            workflow_candidates=[],
        )

        roteamento = self.module._definir_roteamento_hibrido(  # type: ignore[attr-defined]
            classificacao,
            "checar health dos founders",
        )

        self.assertEqual(roteamento.execution_mode, "deterministico")
        self.assertTrue(roteamento.deterministic_fast_mode)
        self.assertEqual(roteamento.effective_neurons, ["na7", "na2", "na6", "na1"])
        self.assertNotIn("na3", roteamento.required_neurons)
        self.assertNotIn("na4", roteamento.required_neurons)

    def test_hybrid_routing_escalates_to_cognitive_when_ambiguous(self) -> None:
        classificacao = self.module.MissionClassification(
            mission_class="ambigua",
            workflow_class="execucao",
            confidence=0.40,
            score=1,
            required_neurons=["na7", "na5", "na9", "na2", "na3", "na4", "na6", "na1"],
            effective_neurons=["na7", "na5", "na9", "na2", "na3", "na4", "na6", "na1"],
            fast_path=False,
            reason_codes=["intent_ambiguous"],
            workflow_candidates=[],
        )

        roteamento = self.module._definir_roteamento_hibrido(  # type: ignore[attr-defined]
            classificacao,
            "definir persona criativa com empatia para novo agente",
        )

        self.assertEqual(roteamento.execution_mode, "cognitivo")
        self.assertFalse(roteamento.deterministic_fast_mode)
        self.assertIn("na3", roteamento.required_neurons)
        self.assertIn("na4", roteamento.required_neurons)
        self.assertIn("classe_ambigua", roteamento.trigger_reasons)

    async def test_criar_agente_returns_classification_and_telemetry(self) -> None:
        async def fake_validate(*args, **kwargs):
            return {"aprovado": True, "avaliacao": "ok", "justificativa": "claro", "raw": {}}

        async def fake_generate_all(*args, **kwargs):
            return {
                "total_files": 8,
                "neuro_files": ["na1.py", "na2.py"],
                "disc_file": "/tmp/disc.yaml",
                "dna_file": "dna.yaml",
                "api_file": "api.py",
            }

        fake_generator = AsyncMock()
        fake_generator.generate_all = AsyncMock(side_effect=fake_generate_all)

        with (
            patch.object(self.module, "_validar_proposito_com_oraculo", side_effect=fake_validate),
            patch.object(self.module, "_gerar_cpf", side_effect=AsyncMock(return_value="/tmp/cpf.py")),
            patch.object(self.module, "_registrar_obsidian", side_effect=AsyncMock(return_value=None)),
            patch.object(self.module, "_solicitar_implantacao_zelador", side_effect=AsyncMock(return_value={"status_code": 200, "ok": True, "destino": "zelador"})),
            patch("shared.arquiteto.neuro_generator.NeuroGenerator", return_value=fake_generator),
        ):
            req = self.module.CriarAgenteRequest(
                nome="AgenteTesteMatematica",
                tipo="pessoa",
                proposito="Criar um novo agente teste de matematica",
                contexto="Teste de regressao apos melhorias do Flynn",
                porta=6010,
            )
            response = await self.module.criar_agente(req)

        body = json.loads(response.body.decode("utf-8"))
        self.assertEqual(body["status"], "criado")
        self.assertIn("classificacao", body)
        self.assertIn("workflow_candidates", body)
        self.assertIn("tempo_total_ms", body)
        self.assertIn("disc_file", body)
        self.assertIn("disco_proposito", body)
        self.assertEqual(body["validacao_oraculo"]["aprovado"], True)
        self.assertEqual(body["implantacao"]["ok"], True)
        self.assertGreaterEqual(body["tempo_total_ms"], 0)
        self.assertIn("agent_birth_materialization", [item["workflow"]["slug"] for item in body["workflow_candidates"]])

    def test_neurogenerator_emits_disc_artifact(self) -> None:
        from shared.arquiteto.neuro_generator import NeuroGenerator

        original_cwd = Path.cwd()
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            os.chdir(tmp_path)
            try:
                generator = NeuroGenerator()
                disc_file = asyncio.run(
                    generator.generate_disc(
                        "AgenteTesteDisc",
                        {
                            "tipo": "cosmologia",
                            "porta": 8100,
                            "proposito": "Materializar agentes com propósito.",
                            "cpf_modelo_inicial": "qwen2.5:7b",
                        },
                    )
                )
            finally:
                os.chdir(original_cwd)

            disc_path = tmp_path / disc_file
            self.assertTrue(disc_path.exists())
            payload = yaml.safe_load(disc_path.read_text(encoding="utf-8"))
            self.assertEqual(payload["agent"]["class"], "founder")
            self.assertEqual(payload["purpose"]["base"], "Materializar agentes com propósito.")

    def test_operational_playbook_has_observability_guards(self) -> None:
        self.assertTrue(PLAYBOOK_PATH.exists())
        payload = yaml.safe_load(PLAYBOOK_PATH.read_text(encoding="utf-8"))
        observabilidade = payload.get("scope", {}).get("observabilidade", {})
        endpoints = observabilidade.get("allowed_health_endpoints", [])
        forbidden = observabilidade.get("forbidden_patterns", [])
        self.assertGreaterEqual(len(endpoints), 3)
        self.assertIn("sensores biométricos", forbidden)


if __name__ == "__main__":
    unittest.main()