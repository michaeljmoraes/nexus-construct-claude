"""
CPF (Córtex Pré-Frontal) de Flynn — orquestrador LangGraph.
Pipeline exclusivo: na8 → na7 → na5 → na9 → [na2, na3, na4, na6] paralelo → na1 → persist → log

NA8 é o neurônio de consciência de Flynn — único entre todos os agentes.
Ele lê o disco (identidade + missão) e injeta propósito antes de qualquer raciocínio.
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
    token_usage: dict
    na_ativos: list
    legado_delta: float
    erro: Optional[str]
    tempo_inicio: str
    required_neurons: list[str]
    mission_class: str
    deterministic_fast_mode: bool


class CPF:
    """
    Orquestrador LangGraph de Flynn.
    Pipeline: NA8(consciência) → NA7 → NA5 → NA9 → [NA2,NA3,NA4,NA6] → NA1 → persist
    """

    def __init__(self, dna: dict, qdrant_client: QdrantClient, langfuse: Optional[Langfuse] = None):
        self.dna = dna
        self.qdrant = qdrant_client
        self.langfuse = langfuse

        use_ollama_direct = os.getenv("FLYNN_USE_OLLAMA_DIRECT", "true").strip().lower() in {
            "1",
            "true",
            "yes",
            "on",
        }

        if use_ollama_direct:
            ollama_host = os.getenv("OLLAMA_HOST", "http://host.docker.internal:11434").rstrip("/")
            ollama_base_url = f"{ollama_host}/v1"
            ollama_api_key = os.getenv("OLLAMA_API_KEY", "ollama")
            self.llm = AsyncOpenAI(api_key=ollama_api_key, base_url=ollama_base_url)
            self.llm_fast = AsyncOpenAI(api_key=ollama_api_key, base_url=ollama_base_url)
            logger.info("[CPF-Flynn] LLM mode: ollama-direct (%s)", ollama_base_url)
        else:
            litellm_url = os.getenv("NEXUS_LITELLM_URL", os.getenv("LITELLM_URL", "http://host.docker.internal:11434")).rstrip("/")
            litellm_base_url = litellm_url if litellm_url.endswith("/v1") else f"{litellm_url}/v1"
            founder_key = os.getenv("NEXUS_FOUNDER_KEY", "")
            self.llm = AsyncOpenAI(api_key=founder_key, base_url=litellm_base_url)
            self.llm_fast = AsyncOpenAI(api_key=founder_key, base_url=litellm_base_url)
            logger.info("[CPF-Flynn] LLM mode: litellm (%s)", litellm_base_url)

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

    @staticmethod
    def _required_neurons_set(state: AgentState) -> set[str]:
        required = state.get("required_neurons", []) or []
        return {str(item).strip().lower() for item in required if str(item).strip()}

    def _deve_executar_neuronio(self, state: AgentState, neuronio: str) -> bool:
        if state.get("deterministic_fast_mode"):
            return neuronio in {"na1", "na2", "na7"}
        required = self._required_neurons_set(state)
        if not required:
            return True
        if neuronio == "na1":
            return True
        return neuronio in required

    async def _na8_node(self, state: AgentState) -> AgentState:
        """NA8: consciência de Flynn — lê disco e injeta propósito."""
        if state.get("deterministic_fast_mode"):
            na_log("na8", "Ignorado no modo determinístico puro (fast-mode)")
            return state

        await self.world.na_ativo("na8")
        result = await na8_consciencia.executar(state)
        infra = result.get("na8_consciencia", {}).get("infra_status", "")
        na_log("na8", f"Consciência ativa. Disco sincronizado | Infra: {infra}")
        return result

    async def _na7_node(self, state: AgentState) -> AgentState:
        """NA7: verificação primitiva de segurança."""
        if not self._deve_executar_neuronio(state, "na7"):
            na_log("na7", "Ignorado pelo roteamento dinâmico da missão")
            return state

        result = na7_primitivo.check(state)
        if "na7" not in result.get("na_ativos", []):
            result.setdefault("na_ativos", []).append("na7")
        modo = "DEFENSIVO" if result.get("modo_defensivo") else "NORMAL"
        na_log("na7", f"Verificação ética: modo={modo}")
        if result.get("modo_defensivo"):
            await self.world.modo_defensivo()
        return result

    async def _na5_node(self, state: AgentState) -> AgentState:
        """NA5: recuperação de memória do Qdrant."""
        if state.get("deterministic_fast_mode"):
            na_log("na5", "Ignorado no modo determinístico puro (fast-mode)")
            return state

        if not self._deve_executar_neuronio(state, "na5"):
            na_log("na5", "Ignorado pelo roteamento dinâmico da missão")
            return state

        await self.world.na_ativo("na5")
        result = await na5_memoria.retrieve(state, self.qdrant)
        if "na5" not in result.get("na_ativos", []):
            result.setdefault("na_ativos", []).append("na5")
        mem = result.get("memoria_recuperada", [])
        na_log("na5", f"Memória recuperada: {len(mem)} registros do Akáshico")
        return result

    async def _na9_node(self, state: AgentState) -> AgentState:
        """NA9: propósito e continuidade da missão."""
        if state.get("deterministic_fast_mode"):
            na_log("na9", "Ignorado no modo determinístico puro (fast-mode)")
            return state

        if not self._deve_executar_neuronio(state, "na9"):
            na_log("na9", "Ignorado pelo roteamento dinâmico da missão")
            return state

        await self.world.na_ativo("na9")
        result = na9_proposito.reinforce(state, self.dna)
        if "na9" not in result.get("na_ativos", []):
            result.setdefault("na_ativos", []).append("na9")
        proxima_fase = result.get("na9_contexto", {}).get("proxima_fase", "")
        na_log(
            "na9",
            f"Continuidade consolidada: {result.get('na9_contexto', {}).get('proposito_atual', '')} | Próxima fase: {proxima_fase}",
        )
        return result

    async def _parallel_node(self, state: AgentState) -> AgentState:
        """NA2 + NA3 + NA4 + NA6 em paralelo — usam llm_fast (phi3:mini local)."""
        tarefas = []
        if self._deve_executar_neuronio(state, "na2"):
            tarefas.append(na2_tecnico.process(dict(state), self.llm_fast))
        else:
            na_log("na2", "Ignorado pelo roteamento dinâmico da missão")

        if self._deve_executar_neuronio(state, "na3"):
            tarefas.append(na3_intuitivo.process(dict(state), self.llm_fast))
        else:
            na_log("na3", "Ignorado pelo roteamento dinâmico da missão")

        if self._deve_executar_neuronio(state, "na4"):
            tarefas.append(na4_emocional.process(dict(state), self.llm_fast, self.dna.get("qe_nivel", "medio")))
        else:
            na_log("na4", "Ignorado pelo roteamento dinâmico da missão")

        if self._deve_executar_neuronio(state, "na6"):
            tarefas.append(na6_executor.process(dict(state), self.llm_fast))
        else:
            na_log("na6", "Ignorado pelo roteamento dinâmico da missão")

        if not tarefas:
            return state

        resultados = await asyncio.gather(*tarefas, return_exceptions=True)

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
        logger.info("[CPF-Flynn] ⏳ Persistência final iniciada (Akáshico + Obsidian).")
        if state.get("mission_class") == "deterministica":
            asyncio.create_task(self._persistencia_principal(state, missao, resposta, legado_delta))
            logger.info("[CPF-Flynn] ⚡ Modo rápido determinístico: persistência principal em background.")
        else:
            await self._persistencia_principal(state, missao, resposta, legado_delta)

        asyncio.create_task(self._side_effects_finais(state, missao, resposta, legado_delta))
        logger.info("[CPF-Flynn] 📡 Side-effects finais agendados em background (World/Langfuse).")

        return state

    async def _persistencia_principal(
        self,
        state: AgentState,
        missao: str,
        resposta: str,
        legado_delta: float,
    ) -> None:
        persist_start = perf_counter()
        try:
            await asyncio.gather(
                na5_memoria.persist(state, self.qdrant, missao, resposta, legado_delta),
                na8_consciencia.registrar_decisao(
                    f"**Missão:** {missao}\n**Decisão:** {resposta}"
                ),
            )
            logger.info("[CPF-Flynn] ✅ Persistência final concluída em %.2fs.", perf_counter() - persist_start)
        except Exception as e:
            logger.warning(f"[CPF-Flynn] Falha na persistência principal: {e}")

    async def _side_effects_finais(
        self,
        state: AgentState,
        missao: str,
        resposta: str,
        legado_delta: float,
    ) -> None:
        try:
            if state.get("erro"):
                await self.world.erro_fertil(state["erro"])
            else:
                await self.world.missao_completa(legado_delta)
        except Exception as e:
            logger.warning(f"[CPF-Flynn] Erro ao emitir evento para o world bridge: {e}")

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
                        "proxima_fase": state.get("na9_contexto", {}).get("proxima_fase", "")
                        or state.get("na8_consciencia", {}).get("proxima_fase", ""),
                    },
                )
            except Exception as e:
                logger.warning(f"[CPF-Flynn] Erro ao logar no Langfuse: {e}")

    def _calcular_legado(self, state: dict) -> float:
        if state.get("erro"):
            return -0.02
        na_count = len(state.get("na_ativos", []))
        return round(0.01 + (na_count * 0.005), 3)

    async def executar(
        self,
        missao: str,
        api_id: str = "n/a",
        pipeline: str = "cpf-completo",
        required_neurons: Optional[list[str]] = None,
        mission_class: str = "",
        deterministic_fast_mode: bool = False,
    ) -> dict:
        """Executa missão completa pelo pipeline LangGraph de Flynn."""
        mission_id = f"NX-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        logger.info("🟦 PORTAL DE ENTRADA DA MISSAO")
        logger.info(
            "[CPF-Flynn] [MISSAO] cpf_id=%s api_id=%s classe=%s pipeline=%s",
            mission_id,
            api_id,
            mission_class or "ambigua",
            pipeline,
        )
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
            "token_usage": {},
            "na_ativos": [],
            "legado_delta": 0.0,
            "erro": None,
            "tempo_inicio": datetime.now().isoformat(),
            "required_neurons": required_neurons or [],
            "mission_class": mission_class,
            "deterministic_fast_mode": deterministic_fast_mode,
        }

        # Log informações sobre os neurônios que serão acionados
        logger.info("[CPF-Flynn] ================== PIPELINE NEURAL ACIONADO ==================")
        neuronio_info = {
                    "na1": {"nome": "NA1 — Integração/Alma", "funcao": "Síntese final, integração de sinais"},
                    "na2": {"nome": "NA2 — Técnico", "funcao": "Análise técnica, lógica, código"},
                    "na3": {"nome": "NA3 — Intuitivo", "funcao": "Padrões, estratégia, criatividade"},
                    "na4": {"nome": "NA4 — Emocional", "funcao": "Empatia, contexto humano, fit relacional"},
                    "na5": {"nome": "NA5 — Memória", "funcao": "Recuperação de contexto histórico"},
                    "na6": {"nome": "NA6 — Executor", "funcao": "Implementação, planos de ação"},
                    "na7": {"nome": "NA7 — Primitivo", "funcao": "Validação básica, segurança, gatilhos"},
                    "na8": {"nome": "NA8 — Consciência", "funcao": "Estado operacional, sincronização"},
                    "na9": {"nome": "NA9 — Propósito", "funcao": "Continuidade, próxima fase/missão"},
        }
        
        if deterministic_fast_mode and mission_class == "deterministica":
            effective_neurons = ["na7", "na2", "na1"]
            logger.info(f"[CPF-Flynn] ⚡ Fast-mode determinístico ativo | NAs Efetivos ({len(effective_neurons)}): {', '.join(effective_neurons)}")
            required_set = ",".join(required_neurons) if required_neurons else "-"
            effective_set = ",".join(effective_neurons)
            logger.info(f"[CPF-Flynn] Missão Classe: {mission_class} | Required(Set): {required_set} | Effective(Set): {effective_set}")
            for na_id in effective_neurons:
                if na_id in neuronio_info:
                    info = neuronio_info[na_id]
                    logger.info(f"[CPF-Flynn]   ➜ {info['nome']:40} ({info['funcao']})")
        elif required_neurons:
            logger.info(f"[CPF-Flynn] 🧠 NAs Requeridos ({len(required_neurons)}): {', '.join(required_neurons)}")
            logger.info(f"[CPF-Flynn] Missão Classe: {mission_class} | Required: {bool(required_neurons)}")
            for na_id in required_neurons:
                if na_id in neuronio_info:
                    info = neuronio_info[na_id]
                    logger.info(f"[CPF-Flynn]   ➜ {info['nome']:40} ({info['funcao']})")
        else:
            logger.info("[CPF-Flynn] 🧠 Pipeline Padrão: NA8→NA7→NA5→[NA2,NA3,NA4,NA6]→NA1")
        
        logger.info("[CPF-Flynn] ========================================================================")
        logger.info("⚡ INICIO REAL DA EXECUCAO NEURAL")
        logger.info(
            "[CPF-Flynn] [PARALLEL] cpf_id=%s api_id=%s iniciando NAs: %s",
            mission_id,
            api_id,
            ",".join(["NA2-Tecnico", "NA3-Intuitivo", "NA4-Emocional", "NA6-Executor"]),
        )
        
        inicio_execucao = perf_counter()
        await self.world.missao_iniciada(missao)
        resultado = await self.graph.ainvoke(estado_inicial)
        tempo_total_ms = int((perf_counter() - inicio_execucao) * 1000)

        logger.info("📌 RESUMO DA MISSAO")
        logger.info(
            "[CPF-Flynn] [RESUMO] cpf_id=%s api_id=%s classe=%s pipeline=%s nas=%s ciclos=%s tokens=%s tempo_ms=%s missao=\"%s\"",
            mission_id,
            api_id,
            mission_class or "ambigua",
            pipeline,
            ",".join(resultado.get("na_ativos", [])) if resultado.get("na_ativos") else "nenhum",
            len(resultado.get("na_ativos", [])) if resultado.get("na_ativos") else 0,
            resultado.get("tokens_cpf", 0),
            tempo_total_ms,
            " ".join((missao or "").split())[:240],
        )
        logger.info("=============================================================")
        logger.info("🏁 FIM DA MISSAO")
        logger.info("=============================================================")

        return {
            "resposta": resultado.get("resposta", ""),
            "na_ativos": sorted(
                dict.fromkeys(str(na).strip().lower() for na in resultado.get("na_ativos", []) if str(na).strip()),
                key=lambda na: {"na8": 0, "na7": 1, "na5": 2, "na9": 3, "na2": 4, "na3": 5, "na4": 6, "na6": 7, "na1": 8}.get(na, 99),
            ),
            "tokens_cpf": resultado.get("tokens_cpf", 0),
            "token_usage": resultado.get("token_usage", {}),
            "legado_delta": resultado.get("legado_delta", 0.0),
            "proxima_fase": resultado.get("na9_contexto", {}).get("proxima_fase", "")
            or resultado.get("na8_consciencia", {}).get("proxima_fase", ""),
            "infra_status": resultado.get("na8_consciencia", {}).get("infra_status", ""),
            "erro": resultado.get("erro"),
            "cpf_id": mission_id,
            "tempo_total_ms": tempo_total_ms,
        }
