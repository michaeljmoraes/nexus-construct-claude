"""
E2E tests for Flynn autonomous creation pipeline (Blocos 2-8).

Covers:
- CreationPayload contract (Bloco 2)
- Full pipeline: Arquiteto → Zelador → health polling (Blocos 3 + 6)
- Guardrails: rate limit, name uniqueness, purpose duplicate, idempotency (Bloco 4)
- Post-creation success criteria (Bloco 6)
- autonomo_full mode (Bloco 7)
- _montar_payload_por_tipo for pessoa and programa (Bloco 2)
"""
from __future__ import annotations

import asyncio
import importlib.util
import sys
import time
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

ROOT = Path(__file__).resolve().parents[2]
API_PATH = ROOT / "agents" / "flynn" / "api.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("flynn_api_e2e", API_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError("Unable to load Flynn API")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class CreationPayloadContractTest(unittest.TestCase):
    """Bloco 2: contrato canônico de payload."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.module = _load_module()

    def test_creation_payload_normalizes_name(self) -> None:
        pl = self.module.CreationPayload(
            nome="Agente Teste 01!",
            tipo="pessoa",
            proposito="verificar integridade",
            porta=5110,
        )
        self.assertNotIn(" ", pl.nome)
        self.assertNotIn("!", pl.nome)

    def test_creation_payload_name_starting_with_digit_gets_prefix(self) -> None:
        pl = self.module.CreationPayload(
            nome="123Agente",
            tipo="pessoa",
            proposito="testar",
            porta=5111,
        )
        self.assertFalse(pl.nome[0].isdigit())

    def test_creation_payload_defaults_missoes_especializadas(self) -> None:
        pl = self.module.CreationPayload(
            nome="Agente",
            tipo="pessoa",
            proposito="testar",
            porta=5112,
        )
        self.assertIsInstance(pl.missoes_especializadas, list)

    def test_montar_payload_por_tipo_pessoa_sets_correct_fields(self) -> None:
        pl = self.module._montar_payload_por_tipo("pessoa", "crie a agente Lara", "")
        self.assertEqual(pl.tipo, "pessoa")
        self.assertIn("integridade", pl.missoes_especializadas)
        self.assertGreaterEqual(pl.porta, self.module._PORTA_PESSOA_MIN)
        self.assertLessEqual(pl.porta, self.module._PORTA_PESSOA_MAX)

    def test_montar_payload_por_tipo_programa_sets_correct_fields(self) -> None:
        pl = self.module._montar_payload_por_tipo("programa", "crie um programa de auditoria", "")
        self.assertEqual(pl.tipo, "programa")
        self.assertIn("sistema", pl.missoes_especializadas)
        self.assertGreaterEqual(pl.porta, self.module._PORTA_PROGRAMA_MIN)
        self.assertLessEqual(pl.porta, self.module._PORTA_PROGRAMA_MAX)

    def test_alocar_porta_segura_avoids_reserved_ports(self) -> None:
        porta = self.module._alocar_porta_segura("pessoa")
        self.assertNotIn(porta, self.module._PORTAS_RESERVADAS)
        self.assertGreaterEqual(porta, self.module._PORTA_PESSOA_MIN)
        self.assertLessEqual(porta, self.module._PORTA_PESSOA_MAX)

    def test_alocar_porta_segura_programa_uses_program_range(self) -> None:
        porta = self.module._alocar_porta_segura("programa")
        self.assertNotIn(porta, self.module._PORTAS_RESERVADAS)
        self.assertGreaterEqual(porta, self.module._PORTA_PROGRAMA_MIN)
        self.assertLessEqual(porta, self.module._PORTA_PROGRAMA_MAX)

    def test_alocar_porta_segura_avoids_used_agentes(self) -> None:
        agentes = {"agentes": {"test-5100": {"url": "http://test:5100/health"}}}
        porta = self.module._alocar_porta_segura("pessoa", agentes)
        self.assertNotEqual(porta, 5100)

    def test_creation_payload_as_dict_truncates_contexto(self) -> None:
        pl = self.module.CreationPayload(
            nome="Agente",
            tipo="pessoa",
            proposito="testar",
            porta=5120,
            contexto="x" * 5000,
        )
        d = pl.as_dict()
        self.assertLessEqual(len(d["contexto"]), 2000)


class GuardrailsTest(unittest.TestCase):
    """Bloco 4: validação de políticas de criação autônoma."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.module = _load_module()

    def setUp(self) -> None:
        # Limpa estado dos guardrails antes de cada teste
        self.module._criacao_historico.clear()
        self.module._criacao_idempotencia.clear()

    def test_guardrail_passes_for_clean_state(self) -> None:
        ok, motivo, cache = self.module._validar_guardrails_criacao(
            "AgenteNovo", "propósito único abc", "ML-100"
        )
        self.assertTrue(ok)
        self.assertIsNone(motivo)
        self.assertIsNone(cache)

    def test_guardrail_blocks_when_rate_limit_exceeded(self) -> None:
        agora = time.time()
        max_por_janela = self.module._CRIACAO_MAX_POR_JANELA
        for i in range(max_por_janela):
            self.module._criacao_historico.append({
                "ts": agora - 10,
                "nome": f"Agente{i}",
                "proposito": f"proposito {i}",
                "mission_id": f"ML-{i:03d}",
            })
        ok, motivo, _ = self.module._validar_guardrails_criacao(
            "AgenteNovo", "propósito diferente", "ML-999"
        )
        self.assertFalse(ok)
        self.assertIn("Rate limit", motivo)

    def test_guardrail_blocks_duplicate_purpose(self) -> None:
        self.module._criacao_historico.append({
            "ts": time.time() - 30,
            "nome": "AgenteAntigo",
            "proposito": "verificar integridade dos dados",
            "mission_id": "ML-001",
        })
        ok, motivo, _ = self.module._validar_guardrails_criacao(
            "AgenteNovo", "verificar integridade dos dados", "ML-002"
        )
        self.assertFalse(ok)
        self.assertIn("propósito idêntico", motivo)

    def test_guardrail_blocks_duplicate_name_in_active_agents(self) -> None:
        agentes = {"agentes": {"agenteduplicado": {"url": "http://x:5200"}}}
        ok, motivo, _ = self.module._validar_guardrails_criacao(
            "AgenteDuplicado", "propósito único xyz", "ML-003", agentes
        )
        self.assertFalse(ok)
        self.assertIn("já está em uso", motivo)

    def test_guardrail_idempotency_returns_cached_result(self) -> None:
        resultado_anterior = {"status": "sucesso", "nome": "AgenteX"}
        self.module._criacao_idempotencia["ML-004"] = resultado_anterior
        ok, motivo, cache = self.module._validar_guardrails_criacao(
            "AgenteX", "propósito x", "ML-004"
        )
        self.assertTrue(ok)
        self.assertIsNone(motivo)
        self.assertEqual(cache, resultado_anterior)

    def test_guardrail_old_history_outside_window_not_counted(self) -> None:
        janela = self.module._CRIACAO_JANELA_SEGUNDOS
        max_por_janela = self.module._CRIACAO_MAX_POR_JANELA
        # Preenche com entradas expiradas
        for i in range(max_por_janela + 2):
            self.module._criacao_historico.append({
                "ts": time.time() - janela - 100,
                "nome": f"AgenteVelho{i}",
                "proposito": f"velho {i}",
                "mission_id": f"ML-V{i}",
            })
        ok, motivo, _ = self.module._validar_guardrails_criacao(
            "AgenteNovissimo", "propósito fresco", "ML-NOVO"
        )
        self.assertTrue(ok)
        self.assertIsNone(motivo)


class FullPipelineTest(unittest.TestCase):
    """Bloco 3 + 6: pipeline completo Arquiteto → Zelador → health."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.module = _load_module()

    def setUp(self) -> None:
        self.module._criacao_historico.clear()
        self.module._criacao_idempotencia.clear()
        self.module.FORCE_COGNITIVE_MODE = False

    def tearDown(self) -> None:
        self.module.FORCE_COGNITIVE_MODE = True

    def _make_payload(self, tipo: str = "pessoa") -> object:
        return self.module.CreationPayload(
            nome="AgenteE2E",
            tipo=tipo,
            proposito="testar pipeline completo",
            porta=5150,
        )

    def test_full_pipeline_success_all_three_criteria(self) -> None:
        """Todos 3 steps ok → status=sucesso."""
        arq_resp = {"ok": True, "status_code": 200, "resposta": {"status": "criado"}}
        zel_resp = {"ok": True, "status_code": 200, "resposta": {"status": "implantando"}}
        health_resp = {"ok": True, "status_code": 200, "url": "http://localhost:5150/health", "tentativas": 3, "elapsed_s": 15.0}

        async def run():
            with (
                patch.object(self.module, "delegar_criar_agente", new=AsyncMock(return_value=arq_resp)),
                patch.object(self.module, "delegar_implantar_agente", new=AsyncMock(return_value=zel_resp)),
                patch.object(self.module, "aguardar_health_agente", new=AsyncMock(return_value=health_resp)),
            ):
                pl = self._make_payload()
                return await self.module._executar_criacao_completa(pl, "ML-E2E-001")

        resultado = asyncio.run(run())
        self.assertEqual(resultado["status"], "sucesso")
        self.assertTrue(resultado["criterios"]["arquivos_gerados"])
        self.assertTrue(resultado["criterios"]["container_up"])
        self.assertTrue(resultado["criterios"]["health_ok"])

    def test_full_pipeline_fails_when_arquiteto_returns_not_ok(self) -> None:
        """Arquiteto retorna não-OK → falha na etapa 1, não avança."""
        arq_resp = {"ok": False, "status_code": 500, "resposta": {"erro": "internal error"}}

        async def run():
            with patch.object(self.module, "delegar_criar_agente", new=AsyncMock(return_value=arq_resp)):
                pl = self._make_payload()
                return await self.module._executar_criacao_completa(pl, "ML-E2E-002")

        resultado = asyncio.run(run())
        self.assertIn(resultado["status"], ("falha", "parcial"))
        self.assertFalse(resultado["criterios"]["arquivos_gerados"])
        self.assertFalse(resultado["criterios"]["container_up"])
        self.assertNotIn("zelador", resultado["etapas"])

    def test_full_pipeline_fails_when_zelador_returns_not_ok(self) -> None:
        """Arquiteto ok mas Zelador falha → container_up=False."""
        arq_resp = {"ok": True, "status_code": 200, "resposta": {"status": "criado"}}
        zel_resp = {"ok": False, "status_code": 503, "resposta": {"erro": "docker error"}}

        async def run():
            with (
                patch.object(self.module, "delegar_criar_agente", new=AsyncMock(return_value=arq_resp)),
                patch.object(self.module, "delegar_implantar_agente", new=AsyncMock(return_value=zel_resp)),
            ):
                pl = self._make_payload()
                return await self.module._executar_criacao_completa(pl, "ML-E2E-003")

        resultado = asyncio.run(run())
        self.assertIn(resultado["status"], ("falha", "parcial"))
        self.assertFalse(resultado["criterios"]["container_up"])
        self.assertNotIn("health", resultado["etapas"])

    def test_full_pipeline_partial_when_health_not_ok(self) -> None:
        """Arquiteto + Zelador ok mas health timeout → status=parcial."""
        arq_resp = {"ok": True, "status_code": 200, "resposta": {}}
        zel_resp = {"ok": True, "status_code": 200, "resposta": {}}
        health_resp = {"ok": False, "ultimo_erro": "timeout", "tentativas": 18, "elapsed_s": 90.0}

        async def run():
            with (
                patch.object(self.module, "delegar_criar_agente", new=AsyncMock(return_value=arq_resp)),
                patch.object(self.module, "delegar_implantar_agente", new=AsyncMock(return_value=zel_resp)),
                patch.object(self.module, "aguardar_health_agente", new=AsyncMock(return_value=health_resp)),
            ):
                pl = self._make_payload()
                return await self.module._executar_criacao_completa(pl, "ML-E2E-004")

        resultado = asyncio.run(run())
        self.assertIn(resultado["status"], ("parcial", "falha"))
        self.assertFalse(resultado["criterios"]["health_ok"])

    def test_full_pipeline_registers_idempotency_on_success(self) -> None:
        """Sucesso completo registra idempotência para a mission_id."""
        arq_resp = {"ok": True, "status_code": 200, "resposta": {}}
        zel_resp = {"ok": True, "status_code": 200, "resposta": {}}
        health_resp = {"ok": True, "tentativas": 2, "elapsed_s": 10.0}

        async def run():
            with (
                patch.object(self.module, "delegar_criar_agente", new=AsyncMock(return_value=arq_resp)),
                patch.object(self.module, "delegar_implantar_agente", new=AsyncMock(return_value=zel_resp)),
                patch.object(self.module, "aguardar_health_agente", new=AsyncMock(return_value=health_resp)),
            ):
                pl = self._make_payload()
                return await self.module._executar_criacao_completa(pl, "ML-IDEM-001")

        asyncio.run(run())
        self.assertIn("ML-IDEM-001", self.module._criacao_idempotencia)

    def test_full_pipeline_programa_type(self) -> None:
        """Pipeline para tipo=programa segue o mesmo contrato."""
        arq_resp = {"ok": True, "status_code": 200, "resposta": {}}
        zel_resp = {"ok": True, "status_code": 200, "resposta": {}}
        health_resp = {"ok": True, "tentativas": 1, "elapsed_s": 5.0}

        async def run():
            with (
                patch.object(self.module, "delegar_criar_agente", new=AsyncMock(return_value=arq_resp)),
                patch.object(self.module, "delegar_implantar_agente", new=AsyncMock(return_value=zel_resp)),
                patch.object(self.module, "aguardar_health_agente", new=AsyncMock(return_value=health_resp)),
            ):
                pl = self._make_payload(tipo="programa")
                return await self.module._executar_criacao_completa(pl, "ML-PROG-001")

        resultado = asyncio.run(run())
        self.assertEqual(resultado["status"], "sucesso")
        self.assertEqual(resultado["tipo"], "programa")


class AutonomoFullModeTest(unittest.TestCase):
    """Bloco 7: modo_operacional=autonomo_full."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.module = _load_module()

    def test_missao_request_accepts_autonomo_full(self) -> None:
        req = self.module.MissaoRequest(
            descricao="crie um agente de teste",
            modo_operacional="autonomo_full",
        )
        self.assertEqual(req.modo_operacional, "autonomo_full")

    def test_missao_request_default_is_normal(self) -> None:
        req = self.module.MissaoRequest(descricao="verificar health")
        self.assertEqual(req.modo_operacional, "normal")

    def test_missao_request_rejects_invalid_mode(self) -> None:
        from pydantic import ValidationError
        with self.assertRaises(ValidationError):
            self.module.MissaoRequest(
                descricao="test",
                modo_operacional="modo_invalido",
            )


if __name__ == "__main__":
    unittest.main()
