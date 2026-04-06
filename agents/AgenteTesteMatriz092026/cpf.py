"""
CPF (Córtex Pré-Frontal) do Arquiteto — orquestrador LangGraph.
Pipeline: na7 → na5 → na9 → [na2, na3, na4, na6] paralelo → na1 → persist → log
"""
import asyncio
import logging
import os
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

logger = logging.getLogger(__name__)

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


class AgentState(TypedDict):
    missao: str
    agente_alvo: str           # nome do agente sendo criado (se aplicável)
    ciclos_restantes: int
    ciclos_totais: int
    modo_defensivo: bool
    smith_attack: bool
    memoria_recuperada: list
    na2_output: str
    na3_output: str
    na4_output: str
    na6_output: str
    na9_contexto: dict
    resposta: str
    tokens_cpf: int
    token_usage: dict
    na_ativos: list
    legado_delta: float
    erro: Optional[str]
    tempo_inicio: str
    required_neurons: list[str]
    mission_class: str
    deterministic_fast_mode: bool


class CPF:
    """Orquestrador LangGraph do Arquiteto. Coordena os 8 NeuroAgentes."""

    def __init__(self, dna: dict, qdrant_client: QdrantClient, langfuse: Optional[Langfuse] = None):
        self.dna = dna
        self.qdrant = qdrant_client
        self.langfuse = langfuse

        use_ollama_direct = os.getenv("ARQUITETO_USE_OLLAMA_DIRECT", "true").strip().lower() in {"1", "true", "yes", "on"}

        if use_ollama_direct:
            ollama_host = os.getenv("OLLAMA_HOST", "http://host.docker.internal:11434").rstrip("/")
            ollama_base_url = f"{ollama_host}/v1"
            ollama_api_key = os.getenv("OLLAMA_API_KEY", "ollama")
            self.llm = AsyncOpenAI(api_key=ollama_api_key, base_url=ollama_base_url)
            self.llm_fast = AsyncOpenAI(api_key=ollama_api_key, base_url=ollama_base_url)
            logger.info("[CPF-Arquiteto] LLM mode: ollama-direct (%s)", ollama_base_url)
        else:
            litellm_url = os.getenv("NEXUS_LITELLM_URL", os.getenv("LITELLM_URL", "http://host.docker.internal:11434")).rstrip("/")
            litellm_base_url = litellm_url if litellm_url.endswith("/v1") else f"{litellm_url}/v1"
            founder_key = os.getenv("NEXUS_FOUNDER_KEY", "")
            self.llm = AsyncOpenAI(api_key=founder_key, base_url=litellm_base_url)
            self.llm_fast = AsyncOpenAI(api_key=founder_key, base_url=litellm_base_url)
            logger.info("[CPF-Arquiteto] LLM mode: litellm (%s)", litellm_base_url)

        self.world = WorldBridge("arquiteto")
        self.graph = self._build_graph()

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
        resultados = await asyncio.gather(
            *(
                tarefa
                for tarefa in [
                    na2_tecnico.process(dict(state), self.llm_fast if hasattr(self, "llm_fast") else self.llm)
                    if self._deve_executar_neuronio(state, "na2")
                    else None,
                    na3_intuitivo.process(dict(state), self.llm_fast if hasattr(self, "llm_fast") else self.llm)
                    if self._deve_executar_neuronio(state, "na3")
                    else None,
                    na4_emocional.process(dict(state), self.llm_fast if hasattr(self, "llm_fast") else self.llm, self.dna.get("qe_nivel", "medio"))
                    if self._deve_executar_neuronio(state, "na4")
                    else None,
                    na6_executor.process(dict(state), self.llm_fast if hasattr(self, "llm_fast") else self.llm)
                    if self._deve_executar_neuronio(state, "na6")
                    else None,
                ]
                if tarefa is not None
            ),
            return_exceptions=True,
        )

        for resultado in resultados:
            if isinstance(resultado, dict):
                for key in ["na2_output", "na3_output", "na4_output", "na6_output"]:
                    if key in resultado:
                        state[key] = resultado[key]
                for na in resultado.get("na_ativos", []):
                    if na not in state.get("na_ativos", []):
                        state.setdefault("na_ativos", []).append(na)

        return state

    async def _na1_node(self, state: AgentState) -> AgentState:
        return await na1_cpf.integrate(state, self.llm, self.dna)

    async def _persist_node(self, state: AgentState) -> AgentState:
        missao = state.get("missao", "")
        resposta = state.get("resposta", "")
        legado_delta = self._calcular_legado(state)
        state["legado_delta"] = legado_delta

        await na5_memoria.persist(state, self.qdrant, missao, resposta, legado_delta)

        if state.get("erro"):
            await self.world.erro_fertil(state["erro"])
        else:
            await self.world.missao_completa(legado_delta)

        if self.langfuse:
            try:
                self.langfuse.trace(
                    name="missao_AgenteTesteMatriz092026",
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
    ) -> dict:
        """Executa a missão completa pelo pipeline LangGraph."""
        required_neurons = required_neurons or []
        effective_neurons = ["na7", "na2", "na6", "na1"] if deterministic_fast_mode else list(required_neurons)
        execution_mode = "deterministico" if deterministic_fast_mode else "cognitivo"
        logger.info("[CPF-Arquiteto] ================== PIPELINE NEURAL ACIONADO ==================")
        logger.info(
            "[CPF-Arquiteto] Modo de execução: %s | mission_class=%s",
            execution_mode,
            mission_class or "desconhecida",
        )
        if deterministic_fast_mode:
            logger.info(
                "[CPF-Arquiteto] ⚡ Fast-mode determinístico ativo | NAs Efetivos (%s): %s",
                len(effective_neurons),
                ", ".join(effective_neurons) or "-",
            )
            logger.info(
                "[CPF-Arquiteto] Missão Classe: %s | Required(Set): %s | Effective(Set): %s",
                mission_class or "desconhecida",
                ",".join(required_neurons) or "-",
                ",".join(effective_neurons) or "-",
            )
            for na_id in effective_neurons:
                if na_id in _NEURONIO_INFO:
                    info = _NEURONIO_INFO[na_id]
                    logger.info("[CPF-Arquiteto]   ➜ %s (%s)", f"{info['nome']:<40}", info["funcao"])
        elif required_neurons:
            logger.info(
                "[CPF-Arquiteto] 🧠 NAs Requeridos (%s): %s",
                len(required_neurons),
                ", ".join(required_neurons),
            )
            logger.info(
                "[CPF-Arquiteto] Missão Classe: %s | Required: %s",
                mission_class or "desconhecida",
                bool(required_neurons),
            )
            for na_id in required_neurons:
                if na_id in _NEURONIO_INFO:
                    info = _NEURONIO_INFO[na_id]
                    logger.info("[CPF-Arquiteto]   ➜ %s (%s)", f"{info['nome']:<40}", info["funcao"])
        else:
            logger.info("[CPF-Arquiteto] 🧠 Pipeline Padrão: NA7→NA5→NA9→[NA2,NA3,NA4,NA6]→NA1")
        logger.info("[CPF-Arquiteto] ========================================================================")
        logger.info(
            "[CPF-Arquiteto] Classificação: class=%s | effective_neurons=%s | required_neurons=%s",
            mission_class or "desconhecida",
            ",".join(effective_neurons) or "-",
            ",".join(required_neurons) or "-",
        )
        estado_inicial: AgentState = {
            "missao": missao,
            "agente_alvo": agente_alvo,
            "ciclos_restantes": 999999,   # Cosmologia não morre
            "ciclos_totais": 999999,
            "modo_defensivo": False,
            "smith_attack": False,
            "memoria_recuperada": [],
            "na2_output": "",
            "na3_output": "",
            "na4_output": "",
            "na6_output": "",
            "na9_contexto": {},
            "resposta": "",
            "tokens_cpf": 0,
            "token_usage": {},
            "na_ativos": [],
            "legado_delta": 0.0,
            "erro": None,
            "tempo_inicio": datetime.now().isoformat(),
            "required_neurons": list(required_neurons),
            "mission_class": mission_class,
            "deterministic_fast_mode": deterministic_fast_mode,
        }

        start_perf = perf_counter()
        await self.world.missao_iniciada(missao)
        resultado = await self.graph.ainvoke(estado_inicial)
        ciclos_consumidos = self._calcular_ciclos(resultado)
        na_ativos_ordenados = self._ordenar_na_ativos(resultado.get("na_ativos", []))
        token_usage = resultado.get("token_usage", {}) if isinstance(resultado.get("token_usage", {}), dict) else {}
        prompt_tokens = int(token_usage.get("prompt_tokens", 0) or 0)
        completion_tokens = int(token_usage.get("completion_tokens", 0) or 0)
        total_tokens = int(resultado.get("tokens_cpf", 0) or token_usage.get("total_tokens", 0) or 0)
        origem = "ollama_local" if os.getenv("ARQUITETO_USE_OLLAMA_DIRECT", "true").strip().lower() in {"1", "true", "yes", "on"} else "litellm_gateway"
        logger.info(
            "[CPF-Arquiteto] ✅ Missão concluída. Tempo: %sms. Tokens: %s (prompt=%s completion=%s origem=%s) | NAs=%s",
            int((perf_counter() - start_perf) * 1000),
            total_tokens,
            prompt_tokens,
            completion_tokens,
            origem,
            ",".join(na_ativos_ordenados) or "-",
        )

        return {
            "resposta": resultado.get("resposta", ""),
            "ciclos_consumidos": ciclos_consumidos,
            "na_ativos": na_ativos_ordenados,
            "tokens_cpf": total_tokens,
            "token_usage": {
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": total_tokens,
            },
            "legado_delta": resultado.get("legado_delta", 0.0),
            "modo_defensivo": resultado.get("modo_defensivo", False),
            "erro": resultado.get("erro"),
            "tempo_total_ms": int((perf_counter() - start_perf) * 1000),
        }
