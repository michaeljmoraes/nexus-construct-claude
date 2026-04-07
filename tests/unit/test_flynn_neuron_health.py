"""Unit tests for Flynn neuron-level health checks."""
from __future__ import annotations

import asyncio
import copy
import importlib.util
import json
import sys
from types import SimpleNamespace
from pathlib import Path
import unittest
from unittest.mock import AsyncMock, patch


ROOT = Path(__file__).resolve().parents[2]
API_PATH = ROOT / "agents" / "flynn" / "api.py"


class _FakeMessage:
    def __init__(self, content: str) -> None:
        self.content = content


class _FakeChoice:
    def __init__(self, content: str) -> None:
        self.message = _FakeMessage(content)


class _FakeResponse:
    def __init__(self, content: str) -> None:
        self.choices = [_FakeChoice(content)]


class _FakeCompletions:
    def __init__(self, responder) -> None:
        self._responder = responder

    async def create(self, **kwargs):
        return _FakeResponse(self._responder(kwargs))


class _FakeChat:
    def __init__(self, responder) -> None:
        self.completions = _FakeCompletions(responder)


class _FakeLLMClient:
    def __init__(self, responder) -> None:
        self.chat = _FakeChat(responder)


class FlynnNeuronHealthTest(unittest.IsolatedAsyncioTestCase):
    """Guard the per-neuron LLM health contract for Flynn."""

    @classmethod
    def setUpClass(cls) -> None:
        spec = importlib.util.spec_from_file_location("flynn_api_health", API_PATH)
        if spec is None or spec.loader is None:
            raise RuntimeError("Unable to load Flynn API")
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        cls.module = module

    async def test_avaliar_saude_neuronios_marks_all_ok_when_llm_answers_ok(self) -> None:
        """All neurons should pass when the model returns the expected answer."""

        self.module.dna = {"cpf_modelo_inicial": "mock-model"}
        self.module.llm_client = _FakeLLMClient(lambda kwargs: "OK")

        payload = await self.module._avaliar_saude_neuronios(timeout_seconds=1.0)  # type: ignore[attr-defined]

        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["neuronios_ok"], payload["neuronios_total"])
        self.assertEqual(len(payload["neuronios"]), 8)
        self.assertTrue(all(n["status"] == "ok" for n in payload["neuronios"]))

    async def test_avaliar_saude_neuronios_reports_invalid_neuron(self) -> None:
        """One invalid answer should degrade the aggregate health."""

        def responder(kwargs):
            prompt = " ".join(msg.get("content", "") for msg in kwargs.get("messages", []))
            return "FAIL" if "NA4" in prompt else "OK"

        self.module.dna = {"cpf_modelo_inicial": "mock-model"}
        self.module.llm_client = _FakeLLMClient(responder)

        payload = await self.module._avaliar_saude_neuronios(timeout_seconds=1.0)  # type: ignore[attr-defined]

        self.assertEqual(payload["status"], "degradado")
        self.assertEqual(payload["neuronios_ok"], 7)
        invalid = [n for n in payload["neuronios"] if n["id"] == "na4"]
        self.assertEqual(invalid[0]["status"], "resposta_invalida")


class FlynnMissionClassifierTest(unittest.TestCase):
    """Guard deterministic classifier for LLM requirement decisions."""

    @classmethod
    def setUpClass(cls) -> None:
        spec = importlib.util.spec_from_file_location("flynn_api_classifier", API_PATH)
        if spec is None or spec.loader is None:
            raise RuntimeError("Unable to load Flynn API")
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        cls.module = module

    def setUp(self) -> None:
        # Classifier tests exercise heuristic logic directly; bypass the feature flag.
        self._orig_force_cognitive = self.module.FORCE_COGNITIVE_MODE
        self.module.FORCE_COGNITIVE_MODE = False

    def tearDown(self) -> None:
        self.module.FORCE_COGNITIVE_MODE = self._orig_force_cognitive

    def test_classifier_marks_operational_mission_as_no_llm(self) -> None:
        payload = self.module._classificar_missao_llm(
            "Verifique health dos containers e colete logs do flynn"
        )
        self.assertEqual(payload.mission_class, "deterministica")
        self.assertFalse(payload.llm_required)
        self.assertIn("na7", payload.required_neurons)

    def test_classifier_marks_creative_mission_as_llm_required(self) -> None:
        payload = self.module._classificar_missao_llm(
            "Criar estratégia original para novo agente com plano criativo"
        )
        self.assertEqual(payload.mission_class, "cognitiva")
        self.assertFalse(payload.llm_required)
        self.assertIn("na2", payload.required_neurons)

    def test_classifier_marks_empty_mission_as_ambiguous(self) -> None:
        payload = self.module._classificar_missao_llm("")
        self.assertEqual(payload.mission_class, "ambigua")
        self.assertTrue(payload.llm_required)
        self.assertIn("empty_or_invalid_mission", payload.reason_codes)

    def test_classifier_uses_fallback_when_keywords_are_missing(self) -> None:
        async def fake_fallback(missao, catalogo):
            return "deterministica"

        original = self.module._classificar_com_deepseek_coder
        self.module._classificar_com_deepseek_coder = fake_fallback
        try:
            payload = asyncio.run(
                self.module._classificar_missao_com_fallback(
                    "florp blitzy qqqr sem referencia conhecida"
                )
            )
        finally:
            self.module._classificar_com_deepseek_coder = original

        self.assertEqual(payload.mission_class, "deterministica")
        self.assertFalse(payload.llm_required)
        self.assertIn("fallback:deterministica", payload.reason_codes)

    def test_classifier_fast_tracks_new_agent_intent_variations(self) -> None:
        frases = [
            "crie um novo agente",
            "faca um agente de teste",
            "criar novo agente agora",
        ]

        for frase in frases:
            payload = self.module._classificar_missao_llm(frase)
            self.assertEqual(payload.mission_class, "deterministica")
            self.assertFalse(payload.llm_required)
            self.assertIn("create_agent_intent:deterministica_fast_track", payload.reason_codes)

    def test_observability_mission_does_not_trigger_creation_preflight(self) -> None:
        missao = "Check de log na8 na9 para conceito do disco"
        resposta = "Proxima fase: Fase 6: DNA Lab — geração autônoma de novos agentes via Arquiteto"

        deve_criar = self.module._deve_criar_agente(missao, resposta)

        self.assertFalse(deve_criar)

    def test_creation_variations_trigger_agent_creation_detection(self) -> None:
        frases = [
            "crie um novo agente",
            "faca um agente de teste",
            "gerar novo agente para onboarding",
        ]

        for frase in frases:
            self.assertTrue(self.module._deve_criar_agente(frase, "ok"))

    def test_creation_intent_prefers_llm_result_when_valid(self) -> None:
        async def fake_llm(_missao: str, _resposta: str):
            return self.module.CreationIntentClassification(
                target_type="programa",
                confidence=0.91,
                source="llm",
                reason="llm:classificacao_explicita",
            )

        original = self.module._classificar_intencao_criacao_llm
        self.module._classificar_intencao_criacao_llm = fake_llm
        try:
            payload = asyncio.run(
                self.module._detectar_intencao_criacao(
                    "crie um novo agente para governanca do sistema",
                    "",
                )
            )
        finally:
            self.module._classificar_intencao_criacao_llm = original

        self.assertEqual(payload.target_type, "programa")
        self.assertEqual(payload.source, "llm")

    def test_creation_intent_falls_back_to_heuristic_when_llm_returns_none(self) -> None:
        async def fake_llm(_missao: str, _resposta: str):
            return self.module.CreationIntentClassification(
                target_type="nenhuma",
                confidence=0.6,
                source="llm",
                reason="llm:nenhuma",
            )

        original = self.module._classificar_intencao_criacao_llm
        self.module._classificar_intencao_criacao_llm = fake_llm
        try:
            payload = asyncio.run(
                self.module._detectar_intencao_criacao(
                    "crie um novo agente chamado Atlas",
                    "",
                )
            )
        finally:
            self.module._classificar_intencao_criacao_llm = original

        self.assertEqual(payload.target_type, "pessoa")
        self.assertEqual(payload.source, "heuristica")

    def test_creation_intent_uses_heuristic_on_llm_failure(self) -> None:
        async def fake_llm(_missao: str, _resposta: str):
            raise RuntimeError("falha simulada")

        original = self.module._classificar_intencao_criacao_llm
        self.module._classificar_intencao_criacao_llm = fake_llm
        try:
            payload = asyncio.run(
                self.module._detectar_intencao_criacao(
                    "criar programa de sistema para traducao",
                    "",
                )
            )
        finally:
            self.module._classificar_intencao_criacao_llm = original

        self.assertEqual(payload.target_type, "programa")
        self.assertEqual(payload.source, "heuristica")

    def test_keyword_catalog_inserts_terms_without_duplicates(self) -> None:
        catalogo = self.module._normalizar_catalogo(None)
        inseridos = self.module._adicionar_termos_catalogo(
            catalogo,
            "deterministica",
            ["Telemetria", "Observabilidade", "Telemetria"],
        )

        self.assertIn("telemetria", inseridos)
        self.assertIn("observabilidade", inseridos)
        self.assertEqual(catalogo["categorias"]["deterministica"].count("telemetria"), 1)

    def test_cpf_dynamic_routing_respects_required_neurons(self) -> None:
        cpf = object.__new__(self.module.CPF)
        state = {
            "required_neurons": ["na7", "na9"],
        }

        self.assertFalse(cpf._deve_executar_neuronio(state, "na8"))
        self.assertTrue(cpf._deve_executar_neuronio(state, "na1"))
        self.assertTrue(cpf._deve_executar_neuronio(state, "na7"))
        self.assertFalse(cpf._deve_executar_neuronio(state, "na2"))

    def test_canonical_na_order_is_stable(self) -> None:
        ordered = self.module._ordenar_na_ativos(["na1", "na7", "na2", "na7", "NA2"])

        self.assertEqual(ordered, ["na7", "na2", "na1"])

    def test_ascii_json_response_escapes_unicode(self) -> None:
        response = self.module.JSONResponse({"mensagem": "ação pronta"})
        body = response.body.decode("utf-8")

        self.assertIn("\\u00e7", body)
        self.assertIn("\\u00e3", body)
        self.assertNotIn("ação", body)


class FlynnAuditEndpointTest(unittest.IsolatedAsyncioTestCase):
    """Guard the audit endpoint that exposes the latest execution snapshot."""

    @classmethod
    def setUpClass(cls) -> None:
        spec = importlib.util.spec_from_file_location("flynn_api_audit", API_PATH)
        if spec is None or spec.loader is None:
            raise RuntimeError("Unable to load Flynn API")
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        cls.module = module

    async def test_ultima_execucao_returns_latest_snapshot(self) -> None:
        self.module._registrar_ultima_execucao({"status": "sucesso", "missao_id": "ML-999", "execucao": {"ok": True}})

        response = await self.module.ultima_execucao()
        body = response.body.decode("utf-8")

        self.assertIn("ML-999", body)
        self.assertIn("sucesso", body)
        self.assertIn("execucao", body)


class FlynnMissionPlanningTest(unittest.IsolatedAsyncioTestCase):
    """Guard mission planning behavior for deterministic creation intents."""

    @classmethod
    def setUpClass(cls) -> None:
        spec = importlib.util.spec_from_file_location("flynn_api_planning", API_PATH)
        if spec is None or spec.loader is None:
            raise RuntimeError("Unable to load Flynn API")
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        cls.module = module

    async def test_creation_phrase_generates_delegation_plan(self) -> None:
        original_exec = self.module._missao_em_execucao
        original_fila = list(self.module._fila_missoes)
        original_estado = copy.deepcopy(self.module._estado_atual)
        original_lock = self.module._lock_missao

        try:
            self.module._missao_em_execucao = None
            self.module._fila_missoes = []
            self.module._estado_atual["missoes"] = []
            self.module._estado_atual["em_execucao"] = False
            self.module._lock_missao = asyncio.Lock()

            fake_classificacao = self.module.MissionClassification(
                mission_class="deterministica",
                llm_required=False,
                required_neurons=["na7", "na8", "na9"],
                confidence=0.9,
                score=2,
                reason_codes=["keyword_match:deterministica"],
            )
            fake_cpf = SimpleNamespace(
                executar=AsyncMock(
                    return_value={
                        "resposta": "Missão determinística processada localmente com sucesso.",
                        "na_ativos": ["na7", "na2", "na1"],
                    }
                )
            )

            with (
                patch.object(self.module, "_classificar_missao_com_fallback", AsyncMock(return_value=fake_classificacao)),
                patch.object(self.module, "cpf_instance", fake_cpf),
            ):
                response = await self.module.receber_missao(
                    self.module.MissaoRequest(
                        descricao="Faca um agente teste",
                        auto_executar=False,
                    )
                )

            payload = json.loads(response.body.decode("utf-8"))
            self.assertEqual(payload["acao_planejada"]["tipo"], "delegar")
            self.assertEqual(payload["acao_planejada"]["destino"], "arquiteto")
        finally:
            self.module._missao_em_execucao = original_exec
            self.module._fila_missoes = original_fila
            self.module._estado_atual = original_estado
            self.module._lock_missao = original_lock


if __name__ == "__main__":
    unittest.main()
