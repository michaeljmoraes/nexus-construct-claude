"""
CPF (Córtex Pré-Frontal) da Calculadora — orquestrador LangGraph.
Pipeline: na7 -> na5 -> na9 -> [na2, na3, na4, na6] paralelo -> na1 -> persist -> log
"""
import asyncio
import logging
import os
import re
from time import perf_counter
from datetime import datetime
from typing import TypedDict, Optional

from langgraph.graph import StateGraph, END
from openai import AsyncOpenAI
from qdrant_client import QdrantClient
from langfuse import Langfuse

from neuro import na1_cpf, na2_tecnico, na3_intuitivo, na4_emocional
from neuro import na5_memoria, na6_executor, na7_primitivo, na9_proposito
from shared.world_bridge import WorldBridge

logger = logging.getLogger("calculadora.cpf")

_CANONICAL_NA_ORDER = ["na7", "na5", "na9", "na2", "na3", "na4", "na6", "na1"]
_CANONICAL_NA_INDEX = {na: idx for idx, na in enumerate(_CANONICAL_NA_ORDER)}
_NEURONIO_INFO = {
    "na1": {"nome": "NA1 — Integração/Alma", "funcao": "Síntese final, integração de sinais"},
    "na2": {"nome": "NA2 — Técnico", "funcao": "Análise técnica, lógica, código"},
    "na3": {"nome": "NA3 — Intuitivo", "funcao": "Padrões, estratégia, criatividade"},
    "na4": {"nome": "NA4 — Emocional", "funcao": "Empatia, contexto humano, fit relacional"},
    "na5": {"nome": "NA5 — Memória", "funcao": "Recuperação de contexto histórico"},
    "na6": {"nome": "NA6 — Executor", "funcao": "Implementação, planos de ação"},
    "na7": {"nome": "NA7 — Primitivo", "funcao": "Validação básica, segurança, gatilhos"},
    "na9": {"nome": "NA9 — Propósito", "funcao": "Continuidade, próxima fase/missão"},
}

# Mapeia o output de um NA para a chave correspondente no AgentState
_NA_OUTPUT_KEY = {
    "na2": "na2_output",
    "na3": "na3_output",
    "na4": "na4_output",
    "na6": "na6_output",
}

# Mapeia o input de um NA para a chave correspondente no AgentState
_NA_INPUT_KEY = {
    "na1": "na1_input_prompt",
    "na2": "na2_input_prompt",
    "na3": "na3_input_prompt",
    "na4": "na4_input_prompt",
    "na6": "na6_input_prompt",
}

_NA_LOG_LABEL = {
    "na1": "NA1-Integrador",
    "na2": "NA2-Tecnico",
    "na3": "NA3-Intuitivo",
    "na4": "NA4-Emocional",
    "na5": "NA5-Memoria",
    "na6": "NA6-Executor",
    "na7": "NA7-Primitivo",
    "na9": "NA9-Proposito",
}

# Placeholders de texto livre que serão substituídos pelo conteúdo do estado
_FREE_TEXT_PLACEHOLDERS = {
    "Todo o conteúdo da missão é listado aqui, sem limites de caracteres,\npreservando quebras de linha e formatação original de Solicitante": "missao",
    "[Todo o conteúdo da missão é listado aqui, sem limites de caracteres,\npreservando quebras de linha e formatação original de Solicitante]": "missao",
    "Prompt completo enviado para o NA1": "na1_input_prompt",
    "Decisões de roteamento e estratégia": "na1_output",
    "Instruções técnicas enviadas ao NA2": "na2_input_prompt",
    "Código ou dados técnicos gerados": "na2_output",
    "Busca semântica e contextual no Egregor": "na3_input_prompt",
    "Insights e padrões detectados": "na3_output",
    "Contexto emocional e regras de tom": "na4_input_prompt",
    "Ajuste de empatia e ressonância final": "na4_output",
    "Dados persistidos no Qdrant/Obsidian": "na5_persist_data",
    "Instruções de execução de ferramentas": "na6_input_prompt",
    "Resultado da ação ou protocolo de saída": "na6_output",
    "Conteúdo final entregue para Solicitante, exibido sem qualquer truncamento": "resposta",
    "[Conteúdo final entregue para Solicitante, exibido sem qualquer truncamento]": "resposta",
}


def _safe_text_len(value: object) -> int:
    if isinstance(value, str):
        return len(value.strip())
    return 0


class AgentState(TypedDict):
    missao: str
    api_id: str
    cpf_id: str
    solicitante_id: str
    solicitante_tipo: str
    solicitante_canal: str
    solicitante_request_id: str
    pipeline: str
    agente_alvo: str
    ciclos_restantes: int
    ciclos_totais: int
    ciclos_consumidos: int
    modo_defensivo: bool
    smith_attack: bool
    memoria_recuperada: list
    na1_input_prompt: str
    na1_output: str
    na2_input_prompt: str
    na2_output: str
    na3_input_prompt: str
    na3_output: str
    na4_input_prompt: str
    na4_output: str
    na5_persist_data: str
    na6_input_prompt: str
    na6_output: str
    na9_contexto: dict
    resposta: str
    tokens_cpf: int
    token_usage: dict
    na_ativos: list
    legado_delta: float
    legado_acumulado: float
    erro: Optional[str]
    tempo_inicio: float
    tempo_total_ms: int
    required_neurons: list[str]
    mission_class: str
    deterministic_fast_mode: bool


class CPF:
    """Orquestrador LangGraph da Calculadora. Coordena os 8 NeuroAgentes."""

    def __init__(
        self,
        dna: dict,
        qdrant_client: QdrantClient,
        langfuse: Optional[Langfuse] = None,
        log_template: Optional[dict] = None,
    ):
        self.dna = dna
        self.qdrant = qdrant_client
        self.langfuse = langfuse
        self.log_template = log_template or {}

        use_ollama_direct = os.getenv("CALCULADORA_USE_OLLAMA_DIRECT", "true").strip().lower() in {"1", "true", "yes", "on"}

        if use_ollama_direct:
            ollama_host = os.getenv("OLLAMA_HOST", "http://host.docker.internal:11434").rstrip("/")
            ollama_base_url = f"{ollama_host}/v1"
            ollama_api_key = os.getenv("OLLAMA_API_KEY", "ollama")
            self.llm = AsyncOpenAI(api_key=ollama_api_key, base_url=ollama_base_url)
            self.llm_fast = AsyncOpenAI(api_key=ollama_api_key, base_url=ollama_base_url)
            logger.info("[CPF-Calculadora] LLM mode: ollama-direct (%s)", ollama_base_url)
        else:
            litellm_url = os.getenv("NEXUS_LITELLM_URL", os.getenv("LITELLM_URL", "http://host.docker.internal:11434")).rstrip("/")
            litellm_base_url = litellm_url if litellm_url.endswith("/v1") else f"{litellm_url}/v1"
            founder_key = os.getenv("NEXUS_FOUNDER_KEY", "")
            self.llm = AsyncOpenAI(api_key=founder_key, base_url=litellm_base_url)
            self.llm_fast = AsyncOpenAI(api_key=founder_key, base_url=litellm_base_url)
            logger.info("[CPF-Calculadora] LLM mode: litellm (%s)", litellm_base_url)

        self.world = WorldBridge("calculadora")
        self.graph = self._build_graph()

    def _template_context(self, state: AgentState, mission_id: str) -> dict[str, str]:
        """Prepara o dicionário de contexto para renderizar o template de log."""
        agent_name = self.dna.get("name") or self.dna.get("agente") or "calculadora"
        ciclos_totais = state.get("ciclos_totais", self.dna.get("ciclos_totais", 0))
        ciclos_restantes = state.get("ciclos_restantes", ciclos_totais)
        token_usage = state.get("token_usage", {})
        legado_acumulado = state.get("legado_acumulado", 0.0)

        context = {
            # --- Identificação do Agente ---
            "AGENT_NAME": agent_name,
            "AGENT_ID": agent_name,
            "AGENT_HOUSE": self.dna.get("casa", "N/A"),
            "AGENT_PROFILE": self.dna.get("subtipo") or self.dna.get("tipo") or "N/A",
            "CPF_MODEL_LEVEL": self.dna.get("cpf_modelo_inicial", "N/A"),
            "CIV_VERSION": os.getenv("NEXUS_CIV_VERSION", "1.0"),

            # --- Identificação da Missão ---
            "ID": mission_id,
            "API_ID": str(state.get("api_id", "n/a")),
            "CPF_ID": str(state.get("cpf_id", mission_id)),
            "PIPELINE": str(state.get("pipeline", "n/a")),
            "MISSION_CLASS": str(state.get("mission_class", "n/a")),
            "SOURCE_AGENT_ID": str(state.get("solicitante_id", "desconhecido")),
            "SOLICITANTE_ID": str(state.get("solicitante_id", "desconhecido")),
            "SOLICITANTE_TIPO": str(state.get("solicitante_tipo", "agente")),
            "SOLICITANTE_CANAL": str(state.get("solicitante_canal", "http")),
            "SOLICITANTE_REQUEST_ID": str(state.get("solicitante_request_id", "n/a")),
            "Solicitante": f"{state.get('solicitante_tipo', 'agente')}:{state.get('solicitante_id', 'desconhecido')}",
            "MISSAO_INTEGRAL": str(state.get("missao", "N/A")),

            # --- Métricas de Ciclos e Tempo ---
            "VALOR": str(ciclos_restantes),
            "TOTAL": str(ciclos_totais),
            "START": str(ciclos_totais),
            "END": str(ciclos_restantes),
            "Custo_Ciclos": str(state.get("ciclos_consumidos", 0)),
            "X": str(state.get("tempo_total_ms", 0)),

            # --- Métricas de Tokens e Memória ---
            "N": str(len(state.get("memoria_recuperada", []))),
            "IN": str(token_usage.get("prompt_tokens", 0)),
            "OUT": str(token_usage.get("completion_tokens", 0)),
            "TOKENS_TOTAL": str(token_usage.get("total_tokens", state.get("tokens_cpf", 0))),
            "NA1_INPUT_PROMPT": str(state.get("na1_input_prompt", "N/A")),
            "NA1_OUTPUT": str(state.get("na1_output", "N/A")),
            "NA2_INPUT_PROMPT": str(state.get("na2_input_prompt", "N/A")),
            "NA2_OUTPUT": str(state.get("na2_output", "N/A")),
            "NA3_INPUT_PROMPT": str(state.get("na3_input_prompt", "N/A")),
            "NA3_OUTPUT": str(state.get("na3_output", "N/A")),
            "NA4_INPUT_PROMPT": str(state.get("na4_input_prompt", "N/A")),
            "NA4_OUTPUT": str(state.get("na4_output", "N/A")),
            "NA5_PERSIST_DATA": str(state.get("na5_persist_data", "N/A")),
            "NA6_INPUT_PROMPT": str(state.get("na6_input_prompt", "N/A")),
            "NA6_OUTPUT": str(state.get("na6_output", "N/A")),
            "RESPOSTA_FINAL": str(state.get("resposta", "N/A")),

            # --- Métricas de Legado ---
            "X.XX": f"{state.get('legado_delta', 0.0):.2f}",
            "Acumulado_Legado": f"{legado_acumulado:.2f}",
        }

        # Adiciona todos os valores do estado que podem ser usados em placeholders de texto livre
        for key, state_key in _FREE_TEXT_PLACEHOLDERS.items():
            context[key] = str(state.get(state_key, "N/A"))

        return context

    @staticmethod
    def _render_template_line(line: str, context: dict[str, str]) -> str:
        """Renderiza uma única linha do template de forma segura, substituindo apenas placeholders [CHAVE]."""
        rendered = line

        if "Todo o conteúdo da missão é listado aqui" in rendered:
            return context.get("missao", "N/A")
        if "Prompt completo enviado para o NA1" in rendered:
            return context.get("na1_input_prompt", "N/A")
        if "Decisões de roteamento e estratégia" in rendered:
            return context.get("na1_output", "N/A")
        if "Instruções técnicas enviadas ao NA2" in rendered:
            return context.get("na2_input_prompt", "N/A")
        if "Código ou dados técnicos gerados" in rendered:
            return context.get("na2_output", "N/A")
        if "Busca semântica e contextual no Egregor" in rendered:
            return context.get("na3_input_prompt", "N/A")
        if "Insights e padrões detectados" in rendered:
            return context.get("na3_output", "N/A")
        if "Contexto emocional e regras de tom" in rendered:
            return context.get("na4_input_prompt", "N/A")
        if "Ajuste de empatia e ressonância final" in rendered:
            return context.get("na4_output", "N/A")
        if "Dados persistidos no Qdrant/Obsidian" in rendered:
            return context.get("na5_persist_data", "N/A")
        if "Instruções de execução de ferramentas" in rendered:
            return context.get("na6_input_prompt", "N/A")
        if "Resultado da ação ou protocolo de saída" in rendered:
            return context.get("na6_output", "N/A")
        if "Conteúdo final entregue para" in rendered:
            return context.get("resposta", "N/A")
        if rendered.startswith("[system.stat] 🪙 Tokens:"):
            return (
                f"[system.stat] 🪙 Tokens: {context.get('IN', '0')} + "
                f"{context.get('OUT', '0')} = {context.get('TOKENS_TOTAL', '0')}"
            )

        placeholder_keys = sorted({str(key) for key in context.keys() if key}, key=len, reverse=True)
        if not placeholder_keys:
            return rendered
        else:
            placeholder_pattern = re.compile(
                "\\[(" + "|".join(re.escape(key) for key in placeholder_keys) + ")\\]"
            )

            def replace_bracketed(match: re.Match[str]) -> str:
                key = match.group(1)
                return context.get(key, match.group(0))

            rendered = placeholder_pattern.sub(replace_bracketed, rendered)

        return rendered

    def _emit_template_section(self, section_key: str, context: dict[str, str]) -> None:
        mission_template = self.log_template.get("mission_cycle_template")
        if not isinstance(mission_template, dict):
            legacy_template = self.log_template.get("missao")
            if isinstance(legacy_template, dict):
                mission_template = legacy_template
            else:
                return

        lines = mission_template.get(section_key)
        if lines is None and section_key == "etapa_b_pipeline":
            lines = mission_template.get("etapa_b_pipeline_verbose")

        if isinstance(lines, str):
            lines = lines.splitlines()
        if not isinstance(lines, list):
            return
        for line in lines:
            text = str(line).rstrip()
            if not text:
                logger.info("")
                continue
            logger.info(self._render_template_line(text, context))

    def _build_graph(self):
        graph = StateGraph(AgentState)

        graph.add_node("na7_check", self._na7_node)
        graph.add_node("na5_memory", self._na5_node)
        graph.add_node("na9_continuity", self._na9_node)
        graph.add_node("execute_parallel", self._parallel_node)
        graph.add_node("na1_integrate", self._na1_node)
        graph.add_node("persist", self._persist_node)

        graph.set_entry_point("na7_check")
        graph.add_edge("na7_check", "na5_memory")
        graph.add_edge("na5_memory", "na9_continuity")
        graph.add_edge("na9_continuity", "execute_parallel")
        graph.add_edge("execute_parallel", "na1_integrate")
        graph.add_edge("na1_integrate", "persist")
        graph.add_edge("persist", END)

        return graph.compile()

    @staticmethod
    def _required_neurons_set(state: AgentState) -> set[str]:
        required = state.get("required_neurons", []) or []
        return {str(item).strip().lower() for item in required if str(item).strip()}

    def _deve_executar_neuronio(self, state: AgentState, neuronio: str) -> bool:
        if state.get("deterministic_fast_mode"):
            return neuronio in {"na1", "na2", "na6", "na7"}
        required = self._required_neurons_set(state)
        if not required:
            return True
        if neuronio == "na1":
            return True
        return neuronio in required

    @staticmethod
    def _ordenar_na_ativos(na_ativos: list[str] | None) -> list[str]:
        if not na_ativos:
            return []
        vistos: list[str] = []
        for na in na_ativos:
            na_norm = str(na).strip().lower()
            if na_norm and na_norm not in vistos:
                vistos.append(na_norm)
        return sorted(vistos, key=lambda na: (_CANONICAL_NA_INDEX.get(na, len(_CANONICAL_NA_ORDER)), na))

    @staticmethod
    def _resumo_missao(missao: str, max_chars: int = 120) -> str:
        texto = " ".join((missao or "").split())
        if len(texto) <= max_chars:
            return texto
        return f"{texto[:max_chars - 3]}..."

    async def _na7_node(self, state: AgentState) -> AgentState:
        return na7_primitivo.check(state)

    async def _na5_node(self, state: AgentState) -> AgentState:
        if state.get("deterministic_fast_mode"):
            return state
        if not self._deve_executar_neuronio(state, "na5"):
            return state
        return await na5_memoria.retrieve(state, self.qdrant)

    async def _na9_node(self, state: AgentState) -> AgentState:
        if state.get("deterministic_fast_mode"):
            return state
        if not self._deve_executar_neuronio(state, "na9"):
            return state
        await self.world.na_ativo("na9")
        return na9_proposito.reinforce(state, self.dna)

    async def _parallel_node(self, state: AgentState) -> AgentState:
        """Executa NAs em paralelo e armazena seus inputs e outputs no estado."""
        async def _executar_com_metricas(na_id: str, coro, input_prompt: str):
            # Armazena o prompt de entrada no estado
            state[f"{na_id}_input_prompt"] = input_prompt
            inicio = perf_counter()
            try:
                resultado_local = await coro
                return na_id, resultado_local, int((perf_counter() - inicio) * 1000), None
            except Exception as exc:
                return na_id, None, int((perf_counter() - inicio) * 1000), exc

        tarefas = []
        # Simulação de prompts de entrada para cada NA
        # Em um cenário real, esses prompts seriam construídos dinamicamente
        if self._deve_executar_neuronio(state, "na2"):
            prompt = f"Análise técnica para a missão: {state['missao']}"
            tarefas.append(("na2", na2_tecnico.process(dict(state), self.llm_fast), prompt))
        if self._deve_executar_neuronio(state, "na3"):
            prompt = f"Análise intuitiva para a missão: {state['missao']}"
            tarefas.append(("na3", na3_intuitivo.process(dict(state), self.llm_fast), prompt))
        if self._deve_executar_neuronio(state, "na4"):
            prompt = f"Análise emocional para a missão: {state['missao']}"
            tarefas.append(("na4", na4_emocional.process(dict(state), self.llm_fast, self.dna.get("qe_nivel", "medio")), prompt))
        if self._deve_executar_neuronio(state, "na6"):
            prompt = f"Plano de execução para a missão: {state['missao']}"
            tarefas.append(("na6", na6_executor.process(dict(state), self.llm_fast), prompt))

        if not tarefas:
            return state

        logger.info(
            "[CPF-Calculadora] [PARALLEL] cpf_id=%s api_id=%s iniciando NAs: %s",
            state.get("cpf_id", "n/a"),
            state.get("api_id", "n/a"),
            ",".join(_NA_LOG_LABEL.get(na_id, na_id.upper()) for na_id, _, _ in tarefas),
        )

        resultados = await asyncio.gather(
            *[_executar_com_metricas(na_id, coro, prompt) for na_id, coro, prompt in tarefas],
            return_exceptions=False,
        )

        for na_id, resultado, duracao_ms, erro in resultados:
            output_key = _NA_OUTPUT_KEY.get(na_id)
            if erro:
                logger.warning("[CPF] [%s] falhou em %sms: %s", na_id.upper(), duracao_ms, erro)
                if output_key:
                    state[output_key] = f"ERRO: {erro}"
                continue

            resultado_texto = ""
            if isinstance(resultado, dict) and output_key:
                resultado_texto = str(resultado.get(output_key, ""))
            elif isinstance(resultado, str):
                resultado_texto = resultado
            logger.info(
                "[CPF-Calculadora] [%s] cpf_id=%s api_id=%s concluído em %sms | output_chars=%s",
                _NA_LOG_LABEL.get(na_id, na_id.upper()),
                state.get("cpf_id", "n/a"),
                state.get("api_id", "n/a"),
                duracao_ms,
                _safe_text_len(resultado_texto),
            )

            if isinstance(resultado, dict) and output_key:
                # Assume que o resultado principal está na chave de output
                state[output_key] = resultado.get(output_key, "Resultado não encontrado no dicionário.")
                # Atualiza na_ativos
                for na in resultado.get("na_ativos", []):
                    if na not in state.get("na_ativos", []):
                        state.setdefault("na_ativos", []).append(na)
            elif isinstance(resultado, str) and output_key:
                 state[output_key] = resultado
            else:
                logger.warning(f"[CPF] Resultado inesperado para {na_id}: {resultado}")

        return state

    async def _na1_node(self, state: AgentState) -> AgentState:
        # Constrói o prompt para o NA1 a partir dos outputs dos outros NAs
        prompt = f"""Missão: {state['missao']}
Contexto da Memória: {len(state.get('memoria_recuperada', []))} fragmentos.
--- Sinais dos NeuroAgentes ---
NA2 (Técnico): {state.get('na2_output', 'N/A')}
NA3 (Intuitivo): {state.get('na3_output', 'N/A')}
NA4 (Emocional): {state.get('na4_output', 'N/A')}
NA6 (Executor): {state.get('na6_output', 'N/A')}
---
Com base nos sinais acima, sintetize a resposta final e o plano de ação.
"""
        state["na1_input_prompt"] = prompt
        inicio = perf_counter()
        resultado = await na1_cpf.integrate(state, self.llm, self.dna)
        logger.info(
            "[CPF-Calculadora] [NA1-Integrador] cpf_id=%s api_id=%s concluído em %sms | resposta_chars=%s",
            state.get("cpf_id", "n/a"),
            state.get("api_id", "n/a"),
            int((perf_counter() - inicio) * 1000),
            _safe_text_len(resultado.get("resposta", "") if isinstance(resultado, dict) else ""),
        )

        if isinstance(resultado, dict):
            state.update(resultado)
        return state

    async def _persist_node(self, state: AgentState) -> AgentState:
        missao = state.get("missao", "")
        resposta = state.get("resposta", "")
        legado_delta = self._calcular_legado(state)
        state["legado_delta"] = legado_delta
        state["legado_acumulado"] = self.dna.get("legado_acumulado", 0.0) + legado_delta
        self.dna["legado_acumulado"] = state["legado_acumulado"]

        persist_info = f"Missão '{missao[:30]}...' e Resposta persistidas. Legado: +{legado_delta:.3f}"
        state["na5_persist_data"] = persist_info

        await na5_memoria.persist(state, self.qdrant, missao, resposta, legado_delta)

        if state.get("erro"):
            await self.world.erro_fertil(state["erro"])
        else:
            await self.world.missao_completa(legado_delta)

        if self.langfuse:
            try:
                self.langfuse.trace(
                    name="missao_calculadora",
                    input={"missao": missao},
                    output={"resposta": resposta},
                    metadata={
                        "na_ativos": state.get("na_ativos", []),
                        "tokens_cpf": state.get("tokens_cpf", 0),
                        "legado_delta": legado_delta,
                    },
                )
            except Exception as e:
                logger.warning(f"[CPF] Erro ao logar no Langfuse: {e}")

        return state

    def _calcular_legado(self, state: dict) -> float:
        if state.get("erro"):
            return -0.05
        na_count = len(state.get("na_ativos", []))
        return round(0.01 + (na_count * 0.005), 3)

    def _calcular_ciclos(self, state: dict) -> int:
        base = 8
        na_count = len(state.get("na_ativos", []))
        return base + (na_count * 2)

    async def executar(
        self,
        missao: str,
        agente_alvo: str = "",
        required_neurons: Optional[list[str]] = None,
        mission_class: str = "",
        deterministic_fast_mode: bool = False,
        api_id: str = "",
        pipeline: str = "cpf-completo",
        solicitante_id: str = "desconhecido",
        solicitante_tipo: str = "agente",
        solicitante_canal: str = "http",
        solicitante_request_id: str = "n/a",
    ) -> dict:
        """Executa a missão completa pelo pipeline LangGraph."""
        required_neurons = required_neurons or []
        mission_id = f"NX-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        start_time = perf_counter()

        ciclos_totais = self.dna.get("ciclos_totais", 1000)
        ciclos_restantes = self.dna.get("ciclos_restantes", ciclos_totais)

        estado_inicial: AgentState = {
            "missao": missao,
            "api_id": api_id or "n/a",
            "cpf_id": mission_id,
            "solicitante_id": solicitante_id,
            "solicitante_tipo": solicitante_tipo,
            "solicitante_canal": solicitante_canal,
            "solicitante_request_id": solicitante_request_id,
            "pipeline": pipeline,
            "agente_alvo": agente_alvo,
            "ciclos_restantes": 999999,
            "ciclos_totais": 999999,
            "modo_defensivo": False,
            "smith_attack": False,
            "memoria_recuperada": [],
            "na2_output": "", "na3_output": "", "na4_output": "", "na6_output": "",
            "na9_contexto": {},
            "resposta": "",
            "tokens_cpf": 0, "token_usage": {},
            "na_ativos": [], "legado_delta": 0.0,
            "erro": None,
            "tempo_inicio": datetime.now().isoformat(),
            "required_neurons": list(required_neurons),
            "mission_class": mission_class,
            "deterministic_fast_mode": deterministic_fast_mode,
        }

        # Log de Recepção
        template_context_recepcao = self._template_context(estado_inicial, mission_id)
        logger.info(
            "[CPF-Calculadora] [MISSAO] cpf_id=%s api_id=%s classe=%s pipeline=%s",
            mission_id,
            api_id or "n/a",
            mission_class or "n/a",
            pipeline,
        )
        logger.info("=============================================================")
        logger.info("🟦 PORTAL DE ENTRADA DA MISSAO")
        logger.info("-------------------------------------------------------------")
        self._emit_template_section("etapa_a_recepcao", template_context_recepcao)
        logger.info("=============================================================")
        logger.info("-----------------------------------------------------------------------------------------------------")
        logger.info("⚡ INICIO REAL DA EXECUCAO NEURAL")
        logger.info("-----------------------------------------------------------------------------------------------------")

        start_perf = perf_counter()
        await self.world.missao_iniciada(missao)
        
        # Execução do Grafo
        resultado_final = await self.graph.ainvoke(estado_inicial)
        logger.info("-----------------------------------------------------------------------------------------------------")
        logger.info("✅ FIM DA EXECUCAO NEURAL")
        logger.info("-----------------------------------------------------------------------------------------------------")
        
        # Preparação para logs finais
        tempo_total_ms = int((perf_counter() - start_perf) * 1000)
        ciclos_consumidos = self._calcular_ciclos(resultado_final)
        na_ativos_ordenados = self._ordenar_na_ativos(resultado_final.get("na_ativos", []))
        token_usage = resultado_final.get("token_usage", {}) if isinstance(resultado_final.get("token_usage", {}), dict) else {}
        
        # Atualiza o estado com os dados finais para o template
        resultado_final["tempo_total_ms"] = tempo_total_ms
        resultado_final["ciclos_consumidos"] = ciclos_consumidos
        resultado_final["na_ativos"] = na_ativos_ordenados
        resultado_final["token_usage"] = token_usage

        # Log do Pipeline e Fechamento
        template_context_final = self._template_context(resultado_final, mission_id)
        self._emit_template_section("etapa_b_pipeline", template_context_final)
        self._emit_template_section("etapa_c_fechamento", template_context_final)

        logger.info("------------------------------------------------------------")
        logger.info("📌 RESUMO DA MISSAO")
        logger.info("------------------------------------------------------------")

        logger.info(
            "[CPF-Calculadora] [RESUMO] cpf_id=%s api_id=%s classe=%s pipeline=%s nas=%s ciclos=%s tokens=%s tempo_ms=%s missao=\"%s\"",
            mission_id,
            api_id or "n/a",
            mission_class or "n/a",
            pipeline,
            ",".join(na_ativos_ordenados) if na_ativos_ordenados else "nenhum",
            ciclos_consumidos,
            token_usage.get("total_tokens", resultado_final.get("tokens_cpf", 0)),
            tempo_total_ms,
            self._resumo_missao(missao),
        )
        logger.info("------------------------------------------------------------")
        logger.info("=============================================================")
        logger.info("🏁 FIM DA MISSAO")
        logger.info("=============================================================")

        total_tokens = int(resultado_final.get("tokens_cpf", 0) or token_usage.get("total_tokens", 0) or 0)

        return {
            "resposta": resultado_final.get("resposta", ""),
            "ciclos_consumidos": ciclos_consumidos,
            "na_ativos": na_ativos_ordenados,
            "tokens_cpf": total_tokens,
            "token_usage": token_usage,
            "legado_delta": resultado_final.get("legado_delta", 0.0),
            "modo_defensivo": resultado_final.get("modo_defensivo", False),
            "erro": resultado_final.get("erro"),
            "tempo_total_ms": tempo_total_ms,
            "cpf_id": mission_id,
        }
