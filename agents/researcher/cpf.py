"""
CPF (Córtex Pré-Frontal) do Researcher — orquestrador LangGraph.
Pipeline: na7 → na5 → na9 → [na2, na3, na4, na6] paralelo → na1 → persist → log
"""
import asyncio
import logging
import os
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


class AgentState(TypedDict):
    missao: str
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
    na_ativos: list
    legado_delta: float
    erro: Optional[str]
    tempo_inicio: str


class CPF:
    """Orquestrador LangGraph do Researcher. Coordena os 8 NeuroAgentes."""

    def __init__(self, dna: dict, qdrant_client: QdrantClient, langfuse: Optional[Langfuse] = None):
        self.dna = dna
        self.qdrant = qdrant_client
        self.langfuse = langfuse

        litellm_url = os.getenv("NEXUS_LITELLM_URL", os.getenv("LITELLM_URL", "http://host.docker.internal:11434"))
        founder_key = os.getenv("NEXUS_FOUNDER_KEY", "")

        self.llm = AsyncOpenAI(api_key=founder_key, base_url=litellm_url)
        self.world = WorldBridge("story")
        self.graph = self._build_graph()

    def _build_graph(self) -> any:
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

    async def _na7_node(self, state: AgentState) -> AgentState:
        """NA7: verificação primitiva instantânea."""
        result = na7_primitivo.check(state)
        if result.get("modo_defensivo"):
            await self.world.modo_defensivo()
        return result

    async def _na5_node(self, state: AgentState) -> AgentState:
        """NA5: recuperação de memória do Qdrant."""
        await self.world.na_ativo("na5")
        return await na5_memoria.retrieve(state, self.qdrant)

    async def _na9_node(self, state: AgentState) -> AgentState:
        """NA9: propósito e continuidade da missão."""
        await self.world.na_ativo("na9")
        return na9_proposito.reinforce(state, self.dna)

    async def _parallel_node(self, state: AgentState) -> AgentState:
        """NA2 + NA3 + NA4 + NA6 em paralelo com asyncio.gather()."""
        resultados = await asyncio.gather(
            na2_tecnico.process(dict(state), self.llm),
            na3_intuitivo.process(dict(state), self.llm),
            na4_emocional.process(dict(state), self.llm, self.dna.get("qe_nivel", "alto")),
            na6_executor.process(dict(state), self.llm),
            return_exceptions=True,
        )

        # Merge outputs de volta ao state
        for resultado in resultados:
            if isinstance(resultado, dict):
                for key in ["na2_output", "na3_output", "na4_output", "na6_output"]:
                    if key in resultado:
                        state[key] = resultado[key]
                # Acumula na_ativos sem duplicatas e emite eventos visuais
                for na in resultado.get("na_ativos", []):
                    if na not in state.get("na_ativos", []):
                        state.setdefault("na_ativos", []).append(na)
                        await self.world.na_ativo(na)

        return state

    async def _na1_node(self, state: AgentState) -> AgentState:
        """NA1: CPF integra todos os outputs via Claude Haiku."""
        return await na1_cpf.integrate(state, self.llm, self.dna)

    async def _persist_node(self, state: AgentState) -> AgentState:
        """Persiste missão + resposta no Akáshico (Qdrant)."""
        missao = state.get("missao", "")
        resposta = state.get("resposta", "")
        legado_delta = self._calcular_legado(state)
        state["legado_delta"] = legado_delta

        await na5_memoria.persist(state, self.qdrant, missao, resposta, legado_delta)

        # Evento visual: missão concluída ou erro fértil
        if state.get("erro"):
            await self.world.erro_fertil(state["erro"])
        else:
            await self.world.missao_completa(legado_delta)

        # Log no Langfuse
        if self.langfuse:
            try:
                self.langfuse.trace(
                    name=f"missao_researcher",
                    input={"missao": missao},
                    output={"resposta": resposta},
                    metadata={
                        "na_ativos": state.get("na_ativos", []),
                        "tokens_cpf": state.get("tokens_cpf", 0),
                        "legado_delta": legado_delta,
                        "encarnacao": self.dna.get("encarnacao_atual", 1),
                    },
                )
            except Exception as e:
                logger.warning(f"[CPF] Erro ao logar no Langfuse: {e}")

        return state

    def _calcular_legado(self, state: dict) -> float:
        """Calcula delta de Legado Score baseado na missão."""
        if state.get("erro"):
            return -0.05
        na_count = len(state.get("na_ativos", []))
        return round(0.01 + (na_count * 0.005), 3)

    def _calcular_ciclos(self, state: dict) -> int:
        """Calcula ciclos consumidos (base + NAs ativos)."""
        base = 8
        na_count = len(state.get("na_ativos", []))
        return base + (na_count * 2)

    async def executar(self, missao: str) -> dict:
        """Executa a missão completa pelo pipeline LangGraph."""
        estado_inicial: AgentState = {
            "missao": missao,
            "ciclos_restantes": self.dna.get("ciclos_restantes", 1000),
            "ciclos_totais": self.dna.get("ciclos_totais", 1000),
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
            "na_ativos": [],
            "legado_delta": 0.0,
            "erro": None,
            "tempo_inicio": datetime.now().isoformat(),
        }

        await self.world.missao_iniciada(missao)
        resultado = await self.graph.ainvoke(estado_inicial)
        ciclos_consumidos = self._calcular_ciclos(resultado)

        return {
            "resposta": resultado.get("resposta", ""),
            "ciclos_consumidos": ciclos_consumidos,
            "na_ativos": resultado.get("na_ativos", []),
            "tokens_cpf": resultado.get("tokens_cpf", 0),
            "legado_delta": resultado.get("legado_delta", 0.0),
            "modo_defensivo": resultado.get("modo_defensivo", False),
            "erro": resultado.get("erro"),
        }
