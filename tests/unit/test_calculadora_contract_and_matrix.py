"""Contract and matrix guards for the calculadora program agent."""
from __future__ import annotations

import asyncio
import ast
import importlib.util
from pathlib import Path
import unittest
from types import SimpleNamespace


ROOT = Path(__file__).resolve().parents[2]


class CalculadoraContractAndMatrixTest(unittest.TestCase):
    """Ensure the program agent keeps the same mission contract and canonical model matrix."""

    def _load_module(self, module_name: str, file_path: Path):
        spec = importlib.util.spec_from_file_location(module_name, file_path)
        self.assertIsNotNone(spec)
        self.assertIsNotNone(spec.loader)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def _missao_request_fields(self, api_path: Path) -> set[str]:
        source = api_path.read_text(encoding="utf-8")
        tree = ast.parse(source)
        for node in tree.body:
            if isinstance(node, ast.ClassDef) and node.name == "MissaoRequest":
                fields: set[str] = set()
                for stmt in node.body:
                    if isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
                        fields.add(stmt.target.id)
                return fields
        self.fail(f"MissaoRequest not found in {api_path}")

    def test_program_mission_contract_matches_person_contract(self) -> None:
        """The calculadora request payload must match the person-agent contract."""

        story_api = ROOT / "agents" / "story" / "api.py"
        calculadora_api = ROOT / "agents" / "programas" / "calculadora" / "api.py"

        story_fields = self._missao_request_fields(story_api)
        calculadora_fields = self._missao_request_fields(calculadora_api)

        self.assertEqual(story_fields, {"descricao", "missao", "prioridade"})
        self.assertEqual(calculadora_fields, story_fields)

        story_source = story_api.read_text(encoding="utf-8")
        calculadora_source = calculadora_api.read_text(encoding="utf-8")
        self.assertIn("def texto_missao(self) -> str", story_source)
        self.assertIn("def texto_missao(self) -> str", calculadora_source)

    def test_calculadora_uses_canonical_local_models(self) -> None:
        """The runtime matrix must reference real Ollama model names, not aliases."""

        dna_file = ROOT / "agents" / "programas" / "calculadora" / "dna.yaml"
        na2_file = ROOT / "agents" / "programas" / "calculadora" / "neuro" / "na2_tecnico.py"
        na3_file = ROOT / "agents" / "programas" / "calculadora" / "neuro" / "na3_intuitivo.py"
        na4_file = ROOT / "agents" / "programas" / "calculadora" / "neuro" / "na4_emocional.py"
        na6_file = ROOT / "agents" / "programas" / "calculadora" / "neuro" / "na6_executor.py"
        na1_file = ROOT / "agents" / "programas" / "calculadora" / "neuro" / "na1_cpf.py"

        dna_source = dna_file.read_text(encoding="utf-8")
        self.assertIn("cpf_modelo_inicial: mistral:7b", dna_source)
        self.assertIn("na2: deepseek-coder:6.7b", dna_source)
        self.assertIn("na3: mistral:7b", dna_source)
        self.assertIn("na4: qwen2.5:7b", dna_source)
        self.assertIn("na6: phi3:mini", dna_source)
        self.assertIn("matriz_observabilidade:", dna_source)
        self.assertIn("template_id: nexus-log-unified-v1", dna_source)
        self.assertIn("verbose_mode_env: NEXUS_VERBOSE_MODE", dna_source)
        self.assertIn("persistencia_volume_env: OBSIDIAN_VAULT_PATH", dna_source)

        self.assertIn('model="deepseek-coder:6.7b"', na2_file.read_text(encoding="utf-8"))
        self.assertIn('model="mistral:7b"', na3_file.read_text(encoding="utf-8"))
        self.assertIn('model="qwen2.5:7b"', na4_file.read_text(encoding="utf-8"))
        self.assertIn('model="phi3:mini"', na6_file.read_text(encoding="utf-8"))
        na1_source = na1_file.read_text(encoding="utf-8")
        self.assertIn('model=dna.get("cpf_modelo_inicial", "mistral:7b")', na1_source)
        self.assertIn('logger = logging.getLogger("calculadora.na1_cpf")', na1_source)
        self.assertIn('logger.debug(f"[NA1] Resposta gerada ({tokens_usados} tokens): {resposta_final[:120]}...")', na1_source)

        for alias in ("qwen-local", "mistral-local", "deepseek-coder-local", "phi3-local"):
            self.assertNotIn(alias, dna_source)
            self.assertNotIn(alias, na2_file.read_text(encoding="utf-8"))
            self.assertNotIn(alias, na3_file.read_text(encoding="utf-8"))
            self.assertNotIn(alias, na4_file.read_text(encoding="utf-8"))
            self.assertNotIn(alias, na6_file.read_text(encoding="utf-8"))

    def test_calculadora_na_logs_follow_person_agent_pattern(self) -> None:
        """Processed NA logs should use explicit namespaces and DEBUG previews."""

        na2_source = (ROOT / "agents" / "programas" / "calculadora" / "neuro" / "na2_tecnico.py").read_text(encoding="utf-8")
        na3_source = (ROOT / "agents" / "programas" / "calculadora" / "neuro" / "na3_intuitivo.py").read_text(encoding="utf-8")
        na4_source = (ROOT / "agents" / "programas" / "calculadora" / "neuro" / "na4_emocional.py").read_text(encoding="utf-8")
        na6_source = (ROOT / "agents" / "programas" / "calculadora" / "neuro" / "na6_executor.py").read_text(encoding="utf-8")

        self.assertIn('logger = logging.getLogger("calculadora.na2_tecnico")', na2_source)
        self.assertIn('logger.debug(f"[NA2] Processado: {output[:120]}...")', na2_source)

        self.assertIn('logger = logging.getLogger("calculadora.na3_intuitivo")', na3_source)
        self.assertIn('logger.debug(f"[NA3] Processado: {output[:120]}...")', na3_source)

        self.assertIn('logger = logging.getLogger("calculadora.na4_emocional")', na4_source)
        self.assertIn('logger.debug(f"[NA4] Processado: {output[:120]}...")', na4_source)

        self.assertIn('logger = logging.getLogger("calculadora.na6_executor")', na6_source)
        self.assertIn('logger.debug(f"[NA6] Processado: {output[:120]}...")', na6_source)

    def test_calculadora_cpf_emits_na_progress_logs_in_info(self) -> None:
        """CPF logs should expose neuron progress without truncated text previews."""

        cpf_source = (ROOT / "agents" / "programas" / "calculadora" / "cpf.py").read_text(encoding="utf-8")
        self.assertIn('logger = logging.getLogger("calculadora.cpf")', cpf_source)
        self.assertIn('"[CPF-Calculadora] [PARALLEL] cpf_id=%s api_id=%s iniciando NAs: %s"', cpf_source)
        self.assertIn('"[CPF-Calculadora] [%s] cpf_id=%s api_id=%s concluído em %sms | output_chars=%s"', cpf_source)
        self.assertIn('"[CPF-Calculadora] [NA1-Integrador] cpf_id=%s api_id=%s concluído em %sms | resposta_chars=%s"', cpf_source)
        self.assertIn('"📌 RESUMO DA MISSAO"', cpf_source)
        self.assertIn('"⚡ INICIO REAL DA EXECUCAO NEURAL"', cpf_source)
        self.assertIn('"🏁 FIM DA MISSAO"', cpf_source)
        self.assertIn('"[CPF-Calculadora] [MISSAO] cpf_id=%s api_id=%s classe=%s pipeline=%s"', cpf_source)
        self.assertIn('"[CPF-Calculadora] [RESUMO] cpf_id=%s api_id=%s classe=%s pipeline=%s nas=%s ciclos=%s tokens=%s tempo_ms=%s missao=\\"%s\\""', cpf_source)

    def test_calculadora_api_reduces_noisy_access_and_http_logs(self) -> None:
        """API config should keep INFO focused on mission processing lines."""

        api_source = (ROOT / "agents" / "programas" / "calculadora" / "api.py").read_text(encoding="utf-8")
        self.assertIn('format="[%(name)s] %(levelname)s: %(message)s"', api_source)
        self.assertIn('logging.getLogger("httpx").setLevel(logging.WARNING)', api_source)
        self.assertIn('logging.getLogger("httpcore").setLevel(logging.WARNING)', api_source)
        self.assertIn('logging.getLogger("uvicorn.access").setLevel(logging.WARNING)', api_source)
        self.assertIn('uvicorn.run(app, host="0.0.0.0", port=8201, access_log=False)', api_source)
        self.assertIn('LOG_TEMPLATE_PATH = Path(__file__).parent / "log_template.yaml"', api_source)
        self.assertIn('LOG_TEMPLATE_VOLUME_RELATIVE = Path("nexus") / "log_templates" / "calculadora.yaml"', api_source)
        self.assertIn('"🚀 INICIO DA MISSAO"', api_source)
        self.assertIn('"🏁 FIM DA MISSAO"', api_source)
        self.assertIn('"[API-Calculadora] [REQ] api_id=%s classe=%s pipeline=%s prioridade=%s missao_chars=%s"', api_source)
        self.assertIn('"[MISSION.TEXT] MISSAO_INTEGRAL_BEGIN"', api_source)
        self.assertIn('"[MISSION.TEXT] MISSAO_INTEGRAL_END"', api_source)
        self.assertIn('"[API-Calculadora] [DONE] api_id=%s pipeline=%s tempo_ms=%s tokens=%s nas=%s cpf_id=%s"', api_source)

    def test_calculadora_log_template_legacy_schema_is_normalized(self) -> None:
        """Legacy log template keys should be normalized before runtime use."""

        api_source = (ROOT / "agents" / "programas" / "calculadora" / "api.py").read_text(encoding="utf-8")
        log_template = (ROOT / "agents" / "programas" / "calculadora" / "log_template.yaml").read_text(encoding="utf-8")

        self.assertIn("def _normalizar_log_template", api_source)
        self.assertIn("agente:", log_template)
        self.assertIn("camada:", log_template)
        self.assertIn("startup:", log_template)
        self.assertIn("missao:", log_template)
        self.assertIn('def _default_log_template() -> dict[str, Any]:', api_source)
        self.assertIn('def _persistir_template_log_no_volume(template_payload: dict[str, Any]) -> Optional[Path]:', api_source)
        self.assertIn('template_payload = _normalizar_log_template(template_payload)', api_source)
        self.assertIn('log_template_runtime = _normalizar_log_template(', api_source)

    def test_calculadora_cpf_uses_log_template_sections(self) -> None:
        """CPF should render log template sections for mission lifecycle."""

        cpf_source = (ROOT / "agents" / "programas" / "calculadora" / "cpf.py").read_text(encoding="utf-8")

        self.assertIn("mission_cycle_template", cpf_source)
        self.assertIn("etapa_a_recepcao", cpf_source)
        self.assertIn("etapa_b_pipeline", cpf_source)
        self.assertIn("etapa_c_fechamento", cpf_source)
        self.assertIn("def _render_template_line", cpf_source)

    def test_calculadora_fastpath_detects_math_operations(self) -> None:
        """Simple arithmetic must be treated as deterministic fast-path."""

        api_source = (ROOT / "agents" / "programas" / "calculadora" / "api.py").read_text(encoding="utf-8")

        self.assertIn('def _extrair_operacoes_matematicas', api_source)
        self.assertIn('def _avaliar_operacoes_matematicas', api_source)
        self.assertIn('"reason_codes": ["expressao_matematica"]', api_source)
        self.assertIn('operacoes = _avaliar_operacoes_matematicas(descricao)', api_source)

    def test_calculadora_fastpath_runtime_math_evaluation(self) -> None:
        """Math expressions should be evaluated deterministically by helper functions."""

        api_module = self._load_module(
            "calculadora_api_runtime",
            ROOT / "agents" / "programas" / "calculadora" / "api.py",
        )

        operacoes = api_module._avaliar_operacoes_matematicas("calcule 42 + 58 e 100 / 4")
        self.assertEqual(operacoes, ["42 + 58 = 100", "100 / 4 = 25"])

        resposta = api_module._resposta_fastpath("calcule 42 + 58 e 100 / 4")
        self.assertEqual(resposta, "42 + 58 = 100\n100 / 4 = 25")

        div_zero = api_module._resposta_fastpath("calcule 9 / 0")
        self.assertIn("indefinido (divisao por zero)", div_zero)

    def test_na1_integrate_sets_na1_output_and_token_usage(self) -> None:
        """NA1 integration should persist synthesis output and token usage in state."""

        na1_module = self._load_module(
            "calculadora_na1_runtime",
            ROOT / "agents" / "programas" / "calculadora" / "neuro" / "na1_cpf.py",
        )

        class _FakeCompletions:
            async def create(self, **kwargs):
                usage = SimpleNamespace(total_tokens=123, prompt_tokens=80, completion_tokens=43)
                message = SimpleNamespace(content="Resposta sintetizada de teste")
                choice = SimpleNamespace(message=message)
                return SimpleNamespace(choices=[choice], usage=usage)

        fake_llm = SimpleNamespace(chat=SimpleNamespace(completions=_FakeCompletions()))
        state = {
            "missao": "teste",
            "na2_output": "",
            "na3_output": "",
            "na4_output": "",
            "na6_output": "",
            "na9_contexto": {},
            "memoria_recuperada": [],
            "na_ativos": [],
        }

        resultado = asyncio.run(na1_module.integrate(state, fake_llm, {"cpf_modelo_inicial": "mistral:7b"}))

        self.assertEqual(resultado.get("resposta"), "Resposta sintetizada de teste")
        self.assertEqual(resultado.get("na1_output"), "Resposta sintetizada de teste")
        self.assertEqual(resultado.get("tokens_cpf"), 123)
        self.assertEqual(
            resultado.get("token_usage"),
            {"prompt_tokens": 80, "completion_tokens": 43, "total_tokens": 123},
        )
        self.assertIn("na1", resultado.get("na_ativos", []))


if __name__ == "__main__":
    unittest.main()
