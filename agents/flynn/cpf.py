"""
CPF (Córtex Pré-Frontal) de Flynn — orquestrador LangGraph.
Pipeline exclusivo: na8 → na7 → na5 → na9 → [na2, na3, na4, na6] paralelo → na1 → persist → log

NA8 é o neurônio de consciência de Flynn — único entre todos os agentes.
Ele lê o disco (identidade + missão) e injeta propósito antes de qualquer raciocínio.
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
from neuro import na5_memoria, na6_executor, na7_primitivo, na8_consciencia, na9_proposito
from shared.world_bridge import WorldBridge
from na_bus import na_log

logger = logging.getLogger("flynn.cpf")


class AgentState(TypedDict):
    missao: str
    ciclos_restantes: Optional[int]
    ciclos_totais: Optional[int]
    modo_defensivo: bool
    smith_attack: bool
    memoria_recuperada: list
    na2_output: str
    na3_output: str
    na4_output: str
    na6_output: str
    na8_consciencia: dict
    na9_contexto: dict
    contexto_adicional: str
    resposta: str
    tokens_cpf: int
    na_ativos: list
    legado_delta: float
    erro: Optional[str]
    tempo_inicio: str


class CPF:
    """
    Orquestrador LangGraph de Flynn.
    Pipeline: NA8(consciência) → NA7 → NA5 → NA9 → [NA2,NA3,NA4,NA6] → NA1 → persist
    """

    def __init__(self, dna: dict, qdrant_client: QdrantClient, langfuse: Optional[Langfuse] = None):
        self.dna = dna
        self.qdrant = qdrant_client
        self.langfuse = langfuse

        litellm_url = os.getenv("LITELLM_URL", "http://localhost:4000")
        founder_key = os.getenv("NEXUS_FOUNDER_KEY", "")

        # Cliente principal — NA1 (integração final): usa modelo completo (Gemini/mistral)
        self.llm = AsyncOpenAI(api_key=founder_key, base_url=litellm_url)
        # Cliente rápido — NA2-NA6 (análises paralelas): usa phi3:mini local, muito mais ágil
        self.llm_fast = AsyncOpenAI(api_key=founder_key, base_url=litellm_url)

        self.world = WorldBridge("flynn")
        self.graph = self._build_graph()

    def _build_graph(self):
        graph = StateGraph(AgentState)

        # Pipeline de Flynn — NA8 entra primeiro (consciência)
        graph.add_node("na8_awaken", self._na8_node)
        graph.add_node("na7_check", self._na7_node)
        graph.add_node("na5_memory", self._na5_node)
        graph.add_node("na9_continuity", self._na9_node)
        graph.add_node("execute_parallel", self._parallel_node)
        graph.add_node("na1_integrate", self._na1_node)
        graph.add_node("persist", self._persist_node)

        graph.set_entry_point("na8_awaken")
        graph.add_edge("na8_awaken", "na7_check")
        graph.add_edge("na7_check", "na5_memory")
        graph.add_edge("na5_memory", "na9_continuity")
        graph.add_edge("na9_continuity", "execute_parallel")
        graph.add_edge("execute_parallel", "na1_integrate")
        graph.add_edge("na1_integrate", "persist")
        graph.add_edge("persist", END)

        return graph.compile()

    async def _na8_node(self, state: AgentState) -> AgentState:
        """NA8: consciência de Flynn — lê disco e injeta propósito."""
        await self.world.na_ativo("na8")
        result = await na8_consciencia.executar(state)
        fase = result.get("na8_consciencia", {}).get("proxima_fase", "")
        infra = result.get("na8_consciencia", {}).get("infra_status", "")
        na_log("na8", f"Consciência ativa. Próxima fase: {fase} | Infra: {infra}")
        return result

    async def _na7_node(self, state: AgentState) -> AgentState:
        """NA7: verificação primitiva de segurança."""
        result = na7_primitivo.check(state)
        modo = "DEFENSIVO" if result.get("modo_defensivo") else "NORMAL"
        na_log("na7", f"Verificação ética: modo={modo}")
        if result.get("modo_defensivo"):
            await self.world.modo_defensivo()
        return result

    async def _na5_node(self, state: AgentState) -> AgentState:
        """NA5: recuperação de memória do Qdrant."""
        await self.world.na_ativo("na5")
        result = await na5_memoria.retrieve(state, self.qdrant)
        mem = result.get("memoria_recuperada", [])
        na_log("na5", f"Memória recuperada: {len(mem)} registros do Akáshico")
        return result

    async def _na9_node(self, state: AgentState) -> AgentState:
        """NA9: propósito e continuidade da missão."""
        await self.world.na_ativo("na9")
        result = na9_proposito.reinforce(state, self.dna)
        na_log("na9", f"Continuidade consolidada: {result.get('na9_contexto', {}).get('proposito_atual', '')}")
        return result

    async def _parallel_node(self, state: AgentState) -> AgentState:
        """NA2 + NA3 + NA4 + NA6 em paralelo — usam llm_fast (phi3:mini local)."""
        resultados = await asyncio.gather(
            na2_tecnico.process(dict(state), self.llm_fast),
            na3_intuitivo.process(dict(state), self.llm_fast),
            na4_emocional.process(dict(state), self.llm_fast, self.dna.get("qe_nivel", "medio")),
            na6_executor.process(dict(state), self.llm_fast),
            return_exceptions=True,
        )

        for resultado in resultados:
            if isinstance(resultado, dict):
                for key in ["na2_output", "na3_output", "na4_output", "na6_output"]:
                    # Only overwrite if the result has a non-empty value — each NA returns
                    # a full state copy so empty keys from other NAs must not overwrite.
                    if resultado.get(key):
                        state[key] = resultado[key]
                for na in resultado.get("na_ativos", []):
                    if na not in state.get("na_ativos", []):
                        state.setdefault("na_ativos", []).append(na)
                        await self.world.na_ativo(na)

        if "na2_output" in state and state["na2_output"]:
            na_log("na2", state["na2_output"])
        if "na3_output" in state and state["na3_output"]:
            na_log("na3", state["na3_output"])
        if "na4_output" in state and state["na4_output"]:
            na_log("na4", state["na4_output"])
        if "na6_output" in state and state["na6_output"]:
            na_log("na6", state["na6_output"])

        return state

    async def _na1_node(self, state: AgentState) -> AgentState:
        """NA1: CPF de Flynn integra consciência + outputs dos NAs."""
        result = await na1_cpf.integrate(state, self.llm, self.dna)
        resp = result.get("resposta", "")
        na_log("na1", f"Integração: {resp}")
        return result

    async def _persist_node(self, state: AgentState) -> AgentState:
        """Persiste missão + resposta no Akáshico e registra decisão no Obsidian."""
        missao = state.get("missao", "")
        resposta = state.get("resposta", "")
        legado_delta = self._calcular_legado(state)
        state["legado_delta"] = legado_delta
        na_log("na1", f"Persistindo missão no Akáshico. Legado delta: {legado_delta:+.3f}")

        await na5_memoria.persist(state, self.qdrant, missao, resposta, legado_delta)

        # Registrar decisão autônoma no Obsidian (exclusivo de Flynn)
        await na8_consciencia.registrar_decisao(
            f"**Missão:** {missao}\n**Decisão:** {resposta}"
        )

        if state.get("erro"):
            await self.world.erro_fertil(state["erro"])
        else:
            await self.world.missao_completa(legado_delta)

        if self.langfuse:
            try:
                self.langfuse.trace(
                    name="missao_flynn",
                    input={"missao": missao},
                    output={"resposta": resposta},
                    metadata={
                        "na_ativos": state.get("na_ativos", []),
                        "tokens_cpf": state.get("tokens_cpf", 0),
                        "legado_delta": legado_delta,
                        "proxima_fase": state.get("na8_consciencia", {}).get("proxima_fase", ""),
                    },
                )
            except Exception as e:
                logger.warning(f"[CPF-Flynn] Erro ao logar no Langfuse: {e}")

        return state

    def _calcular_legado(self, state: dict) -> float:
        if state.get("erro"):
            return -0.02
        na_count = len(state.get("na_ativos", []))
        return round(0.01 + (na_count * 0.005), 3)

    async def executar(self, missao: str) -> dict:
        """Executa missão completa pelo pipeline LangGraph de Flynn."""
        estado_inicial: AgentState = {
            "missao": missao,
            "ciclos_restantes": None,   # Flynn é imortal
            "ciclos_totais": None,
            "modo_defensivo": False,
            "smith_attack": False,
            "memoria_recuperada": [],
            "na2_output": "",
            "na3_output": "",
            "na4_output": "",
            "na6_output": "",
            "na8_consciencia": {},
            "na9_contexto": {},
            "contexto_adicional": "",
            "resposta": "",
            "tokens_cpf": 0,
            "na_ativos": [],
            "legado_delta": 0.0,
            "erro": None,
            "tempo_inicio": datetime.now().isoformat(),
        }

        await self.world.missao_iniciada(missao)
        resultado = await self.graph.ainvoke(estado_inicial)

        return {
            "resposta": resultado.get("resposta", ""),
            "na_ativos": resultado.get("na_ativos", []),
            "tokens_cpf": resultado.get("tokens_cpf", 0),
            "legado_delta": resultado.get("legado_delta", 0.0),
            "proxima_fase": resultado.get("na8_consciencia", {}).get("proxima_fase", ""),
            "infra_status": resultado.get("na8_consciencia", {}).get("infra_status", ""),
            "erro": resultado.get("erro"),
        }
