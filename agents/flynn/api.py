"""
API REST de Flynn — porta 8090 (API) + 8091 (Painel Delphus).
Clone Digital do Delphus. Construtor da Grid. Guardião do roadmap do Nexus.
Flynn gerencia seu próprio ciclo de consciência — não depende de agendador externo.
"""
import asyncio
import unicodedata
from dataclasses import dataclass
import json
import logging
import os
import re
import shlex
import sys
import time
import uuid
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Literal, Optional

import uvicorn
import yaml
import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse as FastAPIJSONResponse
from pydantic import BaseModel
from openai import AsyncOpenAI
from qdrant_client import QdrantClient
from langfuse import Langfuse

project_root = Path(__file__).parent.parent.parent
load_dotenv(project_root / ".env")
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(Path(__file__).parent))

from cpf import CPF
from action_router import ActionPlan, planear
from delegation import (
    criar_agente as delegar_criar_agente,
    implantar_agente as delegar_implantar_agente,
    aguardar_health_agente,
    delegar_para_arquiteto,
    delegar_para_dem,
    delegar_missao_com_task,
    delegar_para_oraculo,
    delegar_para_zelador,
)
from host_exec import exec_enabled, executar_comando
from shared.nexus_workflows import (
    list_workflows,
    match_workflows,
    workflow_catalog_summary,
    workflow_match_to_dict,
    workflow_to_dict,
)
from shared.disc import apply_task_to_disc, build_task_context, build_task_record
from neuro import na5_memoria, na8_consciencia
import checkpoint as ckpt

# ── Logging verboso ────────────────────────────────────────────────────────────
logger = logging.getLogger("flynn.api")
logger.setLevel(os.getenv("NEXUS_LOG_LEVEL", "DEBUG"))
if not logger.handlers:
    _handler = logging.StreamHandler()
    _handler.setFormatter(logging.Formatter(
        "%(asctime)s [%(name)s] %(levelname)s: %(message)s",
        datefmt="%H:%M:%S",
    ))
    logger.addHandler(_handler)
logger.propagate = False


class JSONResponse(FastAPIJSONResponse):
    """JSON response that escapes non-ASCII characters for console safety."""

    @staticmethod
    def render(content: Any) -> bytes:
        return json.dumps(content, ensure_ascii=True, default=str).encode("utf-8")

# ── Estado global ──────────────────────────────────────────────────────────────
dna: dict = {}
cpf_instance: CPF = None
qdrant_client: QdrantClient = None
_ciclo_task: Optional[asyncio.Task] = None
_pausar_ciclo: bool = False

# Estado em tempo real — lido pelo painel
_estado_atual: dict = {
    "na_ativos": [],
    "missao_atual": "",
    "em_execucao": False,
    "ultimo_ciclo": "",
    "infra_status": "desconhecida",
    "proxima_fase": "",
    "missoes": [],          # log das últimas missões
    "atividade_recente": [], # log verboso para o painel
    "checkpoint_disponivel": False,
    "checkpoint_missao": "",
}
_ultima_execucao: dict = {}

_CANONICAL_NA_ORDER = ["na8", "na7", "na5", "na9", "na2", "na3", "na4", "na6", "na1"]
_CANONICAL_NA_INDEX = {na: idx for idx, na in enumerate(_CANONICAL_NA_ORDER)}

# ── Controle de missões sequencial ──────────────────────────────────────────────
_missao_em_execucao: Optional[str] = None  # ID da missão em execução
_fila_missoes: list[dict] = []  # Fila de missões aguardando
_lock_missao: asyncio.Lock = None  # Lock para acesso thread-safe

# ── Cache de keywords determinísticas (O(1) lookup) ──────────────────────────────
_deterministic_keywords_set: set[str] = set()  # Carregado ao iniciar

_CONFIG_PATH = Path(__file__).parent / "ciclo_config.json"
_MISSOES_PATH = Path(__file__).parent / "missoes_log.json"
_TAREFAS_PATH = Path(__file__).parent / "tarefas_log.json"
_DEFAULT_INTERVAL = 1800
_ZELADOR_CACHE_TTL = int(os.getenv("FLYNN_ZELADOR_CACHE_TTL", "15"))
_HEALTH_CACHE_TTL = int(os.getenv("FLYNN_HEALTH_CACHE_TTL", "30"))
FORCE_COGNITIVE_MODE = os.getenv("NEXUS_FORCE_COGNITIVE_MISSIONS", "true").strip().lower() in {"1", "true", "yes", "on"}
_zelador_cache_payload: dict = {}
_zelador_cache_ts: float = 0.0
_health_cache_payload: dict = {}
_health_cache_ts: float = 0.0
llm_client: AsyncOpenAI | None = None
health_llm_client: AsyncOpenAI | None = None
_tarefas_estado: dict[str, dict[str, Any]] = {}

_CPF_KEYWORDS_SEED_PATH = Path(__file__).parent / "cpf_keywords.yaml"
_OBS_PLAYBOOK_PATH = Path(__file__).parent / "operational_playbook.yaml"
_BOOT_ID = uuid.uuid4().hex[:8]

# ── Guardrails de autonomia ───────────────────────────────────────────────────
_CRIACAO_JANELA_SEGUNDOS: int = int(os.getenv("FLYNN_CRIACAO_JANELA_SEGUNDOS", "3600"))
_CRIACAO_MAX_POR_JANELA: int = int(os.getenv("FLYNN_CRIACAO_MAX_POR_JANELA", "5"))
_PORTA_PESSOA_MIN: int = int(os.getenv("ARQUITETO_PORTA_PESSOA_MIN", os.getenv("FLYNN_PORTA_PESSOA_MIN", "5500")))
_PORTA_PESSOA_MAX: int = int(os.getenv("ARQUITETO_PORTA_PESSOA_MAX", os.getenv("FLYNN_PORTA_PESSOA_MAX", "5999")))
_PORTA_PROGRAMA_MIN: int = int(os.getenv("ARQUITETO_PORTA_PROGRAMA_MIN", os.getenv("FLYNN_PORTA_PROGRAMA_MIN", "9500")))
_PORTA_PROGRAMA_MAX: int = int(os.getenv("ARQUITETO_PORTA_PROGRAMA_MAX", os.getenv("FLYNN_PORTA_PROGRAMA_MAX", "9999")))
# Portas já alocadas pelo sistema que não podem ser reutilizadas
_PORTAS_RESERVADAS: frozenset[int] = frozenset({
    3000, 3001, 4000, 5432, 5678,
    6333, 6334, 6379,
    8001, 8002, 8090, 8091, 8100, 8101, 8114,
    8200, 8201, 8202, 8203,
    9001, 9002, 9003, 9004, 9005, 9006,
    11434, 25565,
})
# Histórico em memória: [{"ts": float, "nome": str, "proposito": str, "mission_id": str}]
_criacao_historico: list[dict[str, Any]] = []
# Idempotência: {mission_id: resultado_dict}
_criacao_idempotencia: dict[str, dict[str, Any]] = {}


def _boot_tag() -> str:
    return f"boot={_BOOT_ID}"


def _cpf_keywords_runtime_path() -> Path:
    """Return the persisted runtime path for the CPF keyword catalog."""
    vault_raw = os.getenv("OBSIDIAN_VAULT_PATH", "")
    base = Path(vault_raw) if vault_raw else project_root / "infra" / "obsidian"
    return base / "agentes" / "flynn" / "cpf_keywords.yaml"


CPF_KEYWORD_CATEGORIES: tuple[str, ...] = ("deterministica", "cognitiva", "ambigua")

CREATE_AGENT_INTENT_PHRASES: tuple[str, ...] = (
    "novo agente",
    "novo agente de teste",
    "criar agente",
    "criar novo agente",
    "crie um agente",
    "crie um novo agente",
    "crie novo agente",
    "faca um agente",
    "faca um agente de teste",
    "faca agente de teste",
    "faça um agente",
    "faça um agente de teste",
    "gerar agente",
    "gerar novo agente",
    "materializar agente",
    "agente de teste",
    "agente teste",
)


def _texto_indica_criacao_agente(texto: str) -> bool:
    texto_norm = _normalizar_texto(texto)
    if not texto_norm:
        return False
    return any(gatilho in texto_norm for gatilho in CREATE_AGENT_INTENT_PHRASES)


def _fila_item_eh_criacao_agente(item: dict[str, Any]) -> bool:
    """Detect whether a queued mission is related to agent creation."""

    descricao = str(item.get("descricao", ""))
    tipo_acao = str(item.get("tipo_acao", ""))
    destino = str(item.get("destino", ""))

    return (
        _texto_indica_criacao_agente(descricao)
        or "criar" in _normalizar_texto(tipo_acao)
        or "arquiteto" in _normalizar_texto(destino)
        or "dem" in _normalizar_texto(destino)
    )


def _default_cpf_keyword_catalog() -> dict:
    """Return the built-in seed keyword catalog for the CPF."""
    return {
        "versao": 1,
        "fallback_model": "deepseek-coder:6.7b",
        "categorias": {
            "deterministica": [
                "health",
                "saude",
                "status",
                "online",
                "verifique",
                "validar",
                "checar",
                "checagem",
                "monitorar",
                "logs",
                "log",
                "container",
                "docker",
                "reiniciar",
                "restart",
                "subir",
                "descer",
                "deploy",
                "compose",
                "endpoint",
                "porta",
                "persistir",
                "registrar",
                "estado",
                "snapshot",
                "sync",
                "backup",
                "listar",
                "obter",
                "salvar",
                "checkpoint",
                # Operações matemáticas e lógicas
                "calcular",
                "calculo",
                "resultado",
                "matematica",
                "soma",
                "somar",
                "multiplicacao",
                "multiplicar",
                "divisao",
                "dividir",
                "subtracao",
                "subtrair",
                "exponencial",
                "raiz",
                "potencia",
                "+",
                "-",
                "*",
                "/",
                "x",
                "vezes",
                "dividido",
                "mais",
                "menos",
            ],
            "cognitiva": [
                "analisar",
                "diagnosticar",
                "diagnostico",
                "investigar",
                "comparar",
                "otimizar",
                "avaliar",
                "decidir",
                "estrategia",
                "estrategico",
                "trade-off",
                "causa raiz",
                "planejar",
                "priorizar",
                "interpretar",
                "resolver",
                "classificar",
                "sintetizar",
                "explicar",
                "contexto",
                "proposito",
                "intencao",
                "arquitetura",
                "melhor caminho",
                "novo agente",
                "criativo",
                "criar",
                "inovar",
                "narrativa",
                "original",
            ],
            "ambigua": [
                "qual melhor",
                "sem contexto",
                "indefinido",
                "talvez",
                "pode ser",
                "nao sei",
                "não sei",
                "algo",
                "isso",
                "aquilo",
                "alguma coisa",
                "ou isso",
                "ou aquilo",
                "depende",
                "mais ou menos",
                "genérico",
                "geral",
                "vago",
            ],
        },
    }


def _normalizar_texto(valor: str) -> str:
    base = unicodedata.normalize("NFKD", valor or "")
    sem_acento = "".join(ch for ch in base if not unicodedata.combining(ch))
    return sem_acento.strip().lower()


def _normalizar_catalogo(catalogo: dict | None) -> dict:
    """Normalize and de-duplicate the keyword catalog."""
    base = _default_cpf_keyword_catalog()
    if isinstance(catalogo, dict):
        base["versao"] = catalogo.get("versao", base["versao"])
        base["fallback_model"] = catalogo.get("fallback_model", base["fallback_model"])
        categorias = catalogo.get("categorias", {})
        if isinstance(categorias, dict):
            for categoria in CPF_KEYWORD_CATEGORIES:
                termos = categorias.get(categoria, [])
                if isinstance(termos, list):
                    base["categorias"][categoria] = termos

    for categoria in CPF_KEYWORD_CATEGORIES:
        vistos: set[str] = set()
        limpos: list[str] = []
        for termo in base["categorias"].get(categoria, []):
            termo_limpo = _normalizar_texto(str(termo))
            if termo_limpo and termo_limpo not in vistos:
                vistos.add(termo_limpo)
                limpos.append(termo_limpo)
        base["categorias"][categoria] = limpos

    return base


def _ler_yaml(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        return data if isinstance(data, dict) else {}
    except Exception as exc:
        logger.warning(f"[Flynn] Falha ao ler catálogo CPF em {path}: {exc}")
        return {}


def _salvar_yaml(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")


def _carregar_cpf_keywords() -> dict:
    """Load seed + runtime keyword catalog and merge them."""
    seed = _normalizar_catalogo(_ler_yaml(_CPF_KEYWORDS_SEED_PATH))
    runtime_path = _cpf_keywords_runtime_path()
    runtime = _normalizar_catalogo(_ler_yaml(runtime_path)) if runtime_path.exists() else _normalizar_catalogo({})
    merged = _normalizar_catalogo(seed)

    for categoria in CPF_KEYWORD_CATEGORIES:
        existentes = set(merged["categorias"].get(categoria, []))
        for termo in runtime["categorias"].get(categoria, []):
            if termo not in existentes:
                merged["categorias"].setdefault(categoria, []).append(termo)
                existentes.add(termo)

    return merged


def _salvar_cpf_keywords_runtime(catalogo: dict) -> None:
    """Persist the keyword catalog to the runtime vault path."""
    _salvar_yaml(_cpf_keywords_runtime_path(), _normalizar_catalogo(catalogo))


async def _persistir_cpf_keywords_obsidian(catalogo: dict, origem: str, termos: list[str], categoria: str) -> None:
    """Mirror keyword catalog changes into Obsidian for long-term auditability."""
    try:
        from shared.obsidian.obsidian_writer import ObsidianWriter

        obs = ObsidianWriter()
        resumo = [
            f"# CPF Keywords — Flynn",
            "",
            f"- Origem: {origem}",
            f"- Categoria: {categoria}",
            f"- Termos adicionados: {', '.join(termos)}",
            f"- Total deterministica: {len(catalogo['categorias'].get('deterministica', []))}",
            f"- Total cognitiva: {len(catalogo['categorias'].get('cognitiva', []))}",
            f"- Total ambigua: {len(catalogo['categorias'].get('ambigua', []))}",
            "",
        ]
        await obs.write(
            "agentes/flynn/cpf_keywords.md",
            "\n".join(resumo),
            frontmatter={
                "agente": "flynn",
                "tipo": "cpf_keywords",
                "versao": catalogo.get("versao", 1),
            },
        )
    except Exception as exc:
        logger.warning(f"[Flynn] Falha ao persistir keywords no Obsidian: {exc}")


def _keywords_catalog() -> dict:
    return _cpf_keywords_catalog


def _inicializar_keywords_catalog() -> dict:
    return _carregar_cpf_keywords()


def _carregar_deterministic_keywords_set() -> set[str]:
    """Load deterministic keywords into a set for O(1) lookup."""
    global _deterministic_keywords_set
    inicio = time.time()
    
    # Tentar carregar do arquivo estendido
    extended_path = Path(__file__).parent / "deterministic_keywords_extended.yaml"
    keywords_set: set[str] = set()
    
    if extended_path.exists():
        try:
            data = yaml.safe_load(extended_path.read_text(encoding="utf-8")) or {}
            if isinstance(data, dict):
                # Coletar todas as palavras de todas as categorias
                for chave, valor in data.items():
                    if isinstance(valor, str) and chave not in ("versao", "categoria", "algoritmo", "tamanho_esperado"):
                        continue
                    if isinstance(valor, list):
                        for termo in valor:
                            normalized = _normalizar_texto(str(termo))
                            if normalized:
                                keywords_set.add(normalized)
        except Exception as exc:
            logger.warning(f"[Flynn] Erro ao carregar keywords estendidas: {exc}")
    
    # Fallback: adicionar keywords padrão do catálogo
    try:
        catalogo = _inicializar_keywords_catalog()
        for categoria in CPF_KEYWORD_CATEGORIES:
            for termo in catalogo.get("categorias", {}).get(categoria, []):
                normalized = _normalizar_texto(str(termo))
                if normalized:
                    keywords_set.add(normalized)
    except Exception as exc:
        logger.warning(f"[Flynn] Erro ao adicionar keywords padrão: {exc}")
    
    _deterministic_keywords_set = keywords_set
    elapsed = time.time() - inicio
    logger.info(f"[Flynn] ✓ Keywords determinísticas carregadas: {len(keywords_set)} termos em {elapsed:.2f}s")
    return keywords_set


def _match_keywords(texto: str, catalogo: dict) -> tuple[str | None, dict[str, list[str]]]:
    """Return the strongest category match and the hits per category."""
    hits: dict[str, list[str]] = {categoria: [] for categoria in CPF_KEYWORD_CATEGORIES}
    texto_norm = _normalizar_texto(texto)

    for categoria in CPF_KEYWORD_CATEGORIES:
        for termo in catalogo.get("categorias", {}).get(categoria, []):
            if termo and termo in texto_norm:
                hits[categoria].append(termo)

    scores = {categoria: len(termos) for categoria, termos in hits.items()}
    melhor_categoria = max(scores, key=scores.get)
    melhor_score = scores[melhor_categoria]

    if melhor_score == 0:
        return None, hits

    empatados = [categoria for categoria, score in scores.items() if score == melhor_score]
    if len(empatados) > 1:
        return None, hits

    if melhor_categoria == "ambigua":
        return "ambigua", hits

    if melhor_score >= 1 and not hits["ambigua"]:
        return melhor_categoria, hits

    return None, hits


async def _classificar_com_deepseek_coder(missao: str, catalogo: dict) -> str:
    """Fallback classifier using the local DeepSeek coder model."""
    modelo = os.getenv("FLYNN_CLASSIFIER_MODEL", catalogo.get("fallback_model", "deepseek-coder:6.7b"))
    ollama_host = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    prompt = (
        "Voce e o CPF. Classifique a missao: "
        f"{missao.strip()} "
        "Responda apenas com uma palavra: deterministica, cognitiva ou ambigua."
    )

    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{ollama_host}/api/generate",
                json={
                    "model": modelo,
                    "prompt": prompt,
                    "stream": False,
                    "options": {"temperature": 0},
                },
            )
            response.raise_for_status()
            body = response.json()

        texto = _normalizar_texto(str(body.get("response", "")))
        for token in ("deterministica", "cognitiva", "ambigua"):
            if token in texto:
                return token

        if "deterministic" in texto:
            return "deterministica"
        if "ambiguous" in texto:
            return "ambigua"
    except Exception as exc:
        logger.warning(f"[Flynn] Fallback DeepSeek falhou: {exc}")

    return "ambigua"


@dataclass(slots=True)
class NeuronHealthSpec:
    """Contrato de verificação básica para um neurônio de Flynn."""

    id: str
    nome: str
    prompt: str
    modelo: str | None = None


@dataclass(slots=True)
class MissionClassification:
    """Classificação determinística de necessidade de LLM para uma missão."""

    mission_class: Literal["deterministica", "cognitiva", "ambigua"]
    llm_required: bool
    required_neurons: list[str]
    confidence: float
    score: int
    reason_codes: list[str]


_cpf_keywords_catalog: dict = _inicializar_keywords_catalog()


def _forced_cognitive_classification(reason: str = "feature_flag:nexus_force_cognitive_missions") -> MissionClassification:
    return MissionClassification(
        mission_class="cognitiva",
        llm_required=False,
        required_neurons=["na1", "na2", "na3", "na4", "na6"],
        confidence=1.0,
        score=999,
        reason_codes=[reason],
    )


def _classificar_missao_llm(missao: str) -> MissionClassification:
    """Classifica a missão com base na base de keywords do CPF."""
    if FORCE_COGNITIVE_MODE:
        return _forced_cognitive_classification()

    texto = (missao or "").strip()
    texto_lower = texto.lower()
    reason_codes: list[str] = []

    if not texto:
        return MissionClassification(
            mission_class="ambigua",
            llm_required=True,
            required_neurons=["na1"],
            confidence=0.35,
            score=0,
            reason_codes=["empty_or_invalid_mission"],
        )

    termos_cognitivos_pesados = (
        "estrategia",
        "estratégia",
        "tradeoff",
        "trade-off",
        "comparar",
        "analisar",
        "arquitetura",
        "roadmap",
        "planejar",
        "otimizar",
        "diagnosticar",
        "criativo",
        "criatividade",
    )

    if _texto_indica_criacao_agente(texto) and not any(token in texto_lower for token in termos_cognitivos_pesados):
        return MissionClassification(
            mission_class="deterministica",
            llm_required=False,
            required_neurons=["na7", "na8", "na9"],
            confidence=0.93,
            score=3,
            reason_codes=["create_agent_intent:deterministica_fast_track"],
        )

    termos_operacionais = (
        "health",
        "saude",
        "diagnostico",
        "verificar",
        "checagem",
        "deploy",
        "container",
        "docker",
        "endpoint",
        "status",
        "log",
        "erro",
        "reiniciar",
        "criar agente",
        "implantar",
    )
    pergunta_livre = (
        ("?" in texto)
        or texto_lower.startswith("qual ")
        or texto_lower.startswith("como ")
        or texto_lower.startswith("por que ")
        or texto_lower.startswith("porque ")
        or texto_lower.startswith("o que ")
    )
    pergunta_curta = len(texto_lower) <= 90 and texto_lower.count("?") <= 1

    if (
        pergunta_livre
        and pergunta_curta
        and not any(token in texto_lower for token in termos_operacionais)
        and not any(token in texto_lower for token in termos_cognitivos_pesados)
    ):
        return MissionClassification(
            mission_class="deterministica",
            llm_required=False,
            required_neurons=["na7", "na8", "na9"],
            confidence=0.82,
            score=1,
            reason_codes=["freeform_short_question:deterministica"],
        )

    if pergunta_livre and not any(token in texto_lower for token in termos_operacionais):
        return MissionClassification(
            mission_class="cognitiva",
            llm_required=False,
            required_neurons=["na1", "na2", "na3", "na4", "na6"],
            confidence=0.74,
            score=1,
            reason_codes=["freeform_question:cognitiva"],
        )

    categoria, hits = _match_keywords(texto, _cpf_keywords_catalog)
    total_hits = sum(len(termos) for termos in hits.values())
    if categoria:
        reason_codes.append(f"keyword_match:{categoria}")
        reason_codes.extend(f"hit:{termo}" for termos in hits.values() for termo in termos)
        if categoria == "deterministica":
            return MissionClassification(
                mission_class="deterministica",
                llm_required=False,
                required_neurons=["na7", "na8", "na9"],
                confidence=min(0.92, 0.70 + (0.05 * total_hits)),
                score=total_hits,
                reason_codes=reason_codes or ["deterministic_keyword_match"],
            )

        if categoria == "cognitiva":
            return MissionClassification(
                mission_class="cognitiva",
                llm_required=False,
                required_neurons=["na1", "na2", "na3", "na4", "na6"],
                confidence=min(0.9, 0.68 + (0.04 * total_hits)),
                score=total_hits,
                reason_codes=reason_codes or ["cognitive_keyword_match"],
            )

        return MissionClassification(
            mission_class="ambigua",
            llm_required=True,
            required_neurons=["na1", "na2", "na6"],
            confidence=0.55,
            score=total_hits,
            reason_codes=reason_codes or ["ambiguous_keyword_match"],
        )

    return MissionClassification(
        mission_class="ambigua",
        llm_required=True,
        required_neurons=["na1", "na2", "na6"],
        confidence=0.3,
        score=0,
        reason_codes=["no_keyword_match"],
    )


async def _classificar_missao_com_fallback(missao: str) -> MissionClassification:
    """Classifica via keywords e usa DeepSeek como fallback quando necessário."""
    if FORCE_COGNITIVE_MODE:
        return _forced_cognitive_classification()

    classificacao = _classificar_missao_llm(missao)
    if not classificacao.llm_required:
        return classificacao

    fallback = await _classificar_com_deepseek_coder(missao, _cpf_keywords_catalog)
    if fallback in CPF_KEYWORD_CATEGORIES:
        return MissionClassification(
            mission_class=fallback,
            llm_required=fallback == "ambigua",
            required_neurons=(
                ["na7", "na8", "na9"]
                if fallback == "deterministica"
                else ["na1", "na2", "na3", "na4", "na6"]
                if fallback == "cognitiva"
                else ["na1", "na2", "na6"]
            ),
            confidence=0.8 if fallback != "ambigua" else 0.45,
            score=classificacao.score,
            reason_codes=classificacao.reason_codes + [f"fallback:{fallback}"],
        )

    return classificacao


NEURON_HEALTH_SPECS: tuple[NeuronHealthSpec, ...] = (
    NeuronHealthSpec("na1", "NA1 — Integração", "Responda apenas OK. Você está apto a sintetizar e integrar sinais do sistema."),
    NeuronHealthSpec("na2", "NA2 — Técnico", "Responda apenas OK. Você consegue analisar problemas técnicos com precisão?"),
    NeuronHealthSpec("na3", "NA3 — Intuitivo", "Responda apenas OK. Você consegue identificar padrões e caminhos estratégicos?"),
    NeuronHealthSpec("na4", "NA4 — Emocional", "Responda apenas OK. Você consegue avaliar contexto humano e impacto relacional?"),
    NeuronHealthSpec("na5", "NA5 — Memória", "Responda apenas OK. Você consegue recuperar e correlacionar contexto histórico?"),
    NeuronHealthSpec("na6", "NA6 — Executor", "Responda apenas OK. Você consegue transformar plano em ação objetiva?"),
    NeuronHealthSpec("na7", "NA7 — Primitivo", "Responda apenas OK. Você consegue aplicar validação básica e segurança?"),
    NeuronHealthSpec("na8", "NA8 — Consciência", "Responda apenas OK. Você consegue ler o estado e manter consciência operacional?"),
)


def _ler_config() -> dict:
    if _CONFIG_PATH.exists():
        try:
            return json.loads(_CONFIG_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"interval_seconds": _DEFAULT_INTERVAL, "enabled": True}


def _salvar_config(cfg: dict) -> None:
    _CONFIG_PATH.write_text(json.dumps(cfg, indent=2), encoding="utf-8")


def _carregar_missoes() -> list:
    """Carrega missões persistidas do disco para sobreviver a restarts."""
    if _MISSOES_PATH.exists():
        try:
            return json.loads(_MISSOES_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return []


def _salvar_missoes() -> None:
    """Persiste as últimas missões em disco."""
    try:
        # Salva sem na_outputs (muito grande) — só dados do painel
        snapshot = []
        for m in _estado_atual.get("missoes", [])[:20]:
            snapshot.append({k: v for k, v in m.items() if k != "na_outputs"})
        _MISSOES_PATH.write_text(json.dumps(snapshot, indent=2, ensure_ascii=False), encoding="utf-8")
    except Exception as e:
        logger.warning(f"[Flynn] Erro ao salvar missões: {e}")


def _carregar_tarefas() -> dict[str, dict[str, Any]]:
    if _TAREFAS_PATH.exists():
        try:
            data = json.loads(_TAREFAS_PATH.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}
    return {}


def _salvar_tarefas() -> None:
    try:
        _TAREFAS_PATH.write_text(json.dumps(_tarefas_estado, indent=2, ensure_ascii=False), encoding="utf-8")
    except Exception as exc:
        logger.warning("[Flynn] Erro ao salvar tarefas: %s", exc)


def _registrar_tarefa(task: dict[str, Any]) -> None:
    _tarefas_estado[task["task_id"]] = task
    _salvar_tarefas()


def _task_metrics() -> dict[str, Any]:
    total = len(_tarefas_estado)
    counts: dict[str, int] = {}
    for item in _tarefas_estado.values():
        status = str(item.get("status", "unknown"))
        counts[status] = counts.get(status, 0) + 1
    return {"total": total, "by_status": counts}


def _child_task_ids(parent_context: dict[str, Any], destino: str) -> tuple[str, str, str]:
    """Derive child task IDs for delegated missions."""
    parent_task_id = parent_context.get("task_id") or parent_context.get("mission_id")
    root_task_id = parent_context.get("root_task_id") or parent_task_id
    child_task_id = f"{parent_task_id}->{destino}"
    return str(child_task_id), str(parent_task_id), str(root_task_id)


def _carregar_disc_flynn() -> dict[str, Any]:
    disc_path = Path(__file__).parent / "disc.yaml"
    if not disc_path.exists():
        return {}
    try:
        data = yaml.safe_load(disc_path.read_text(encoding="utf-8")) or {}
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _salvar_disc_flynn(disc: dict[str, Any]) -> None:
    disc_path = Path(__file__).parent / "disc.yaml"
    disc_path.write_text(yaml.safe_dump(disc, allow_unicode=True, sort_keys=False), encoding="utf-8")


async def _atualizar_disc_work(task_context: dict[str, Any], status: str, blockers: list[str] | None = None) -> None:
    disc = _carregar_disc_flynn()
    if not disc:
        return
    atualizado = apply_task_to_disc(
        disc,
        task_context=task_context,
        role="leader",
        status=status,
        blockers=blockers,
        next_checkpoint="mission_update",
        default_report_to="delphus",
        default_max_parallel_tasks=5,
        default_escalation_targets=["oraculo", "delphus"],
    )
    await asyncio.to_thread(_salvar_disc_flynn, atualizado)


def _log_atividade(msg: str) -> None:
    """Registra no estado em tempo real para o painel ver."""
    ts = datetime.now().strftime("%H:%M:%S")
    entry = {"ts": ts, "msg": msg}
    _estado_atual["atividade_recente"].insert(0, entry)
    _estado_atual["atividade_recente"] = _estado_atual["atividade_recente"][:20]


def _registrar_ultima_execucao(payload: dict) -> None:
    """Persist the latest mission execution snapshot in memory for audit endpoints."""

    global _ultima_execucao
    _ultima_execucao = {
        **payload,
        "registrado_em": datetime.now().isoformat(),
    }
    logger.debug(
        "[Flynn] Última execução registrada: missao_id=%s status=%s",
        payload.get("missao_id", "-"),
        payload.get("status", "-"),
    )


def _ordenar_na_ativos(na_ativos: list[str] | None) -> list[str]:
    """Normaliza e ordena neurônios ativos pela ordem canônica de Flynn."""
    if not na_ativos:
        return []

    vistos: list[str] = []
    for na in na_ativos:
        na_norm = str(na).strip().lower()
        if na_norm and na_norm not in vistos:
            vistos.append(na_norm)

    return sorted(vistos, key=lambda na: (_CANONICAL_NA_INDEX.get(na, len(_CANONICAL_NA_ORDER)), na))


def _registrar_missao(
    missao_id: str,
    missao: str,
    status: str,
    obs: str = "",
    resposta: str = "",
    na_ativos: list = None,
    na_outputs: dict = None,
    tokens: int = 0,
    tempo_total_ms: int = 0,
    classificacao: dict | None = None,
    execucao: dict | None = None,
) -> None:
    """Mantém log das últimas missões para o painel — com dados completos para modal."""
    na_ativos_ordenados = _ordenar_na_ativos(na_ativos)
    entry = {
        "id": missao_id,
        "missao": missao,           # sem truncar — modal precisa do texto completo
        "status": status,
        "obs": obs,
        "resposta": resposta,
        "na_ativos": na_ativos_ordenados,
        "na_outputs": na_outputs or {},
        "tokens": tokens,
        "tempo_total_ms": int(tempo_total_ms or 0),
        "classificacao": classificacao or {},
        "execucao": execucao or {},
        "nas": na_ativos_ordenados,   # compatibilidade com painel (coluna NAs)
        "timestamp": datetime.now().isoformat(),
    }
    for i, m in enumerate(_estado_atual["missoes"]):
        if m["id"] == missao_id:
            # Preserva dados existentes se novo status não trouxer resposta ainda
            if not resposta:
                entry["resposta"] = m.get("resposta", "")
                entry["na_ativos"] = _ordenar_na_ativos(m.get("na_ativos", []))
                entry["na_outputs"] = m.get("na_outputs", {})
                entry["tokens"] = m.get("tokens", 0)
                entry["tempo_total_ms"] = m.get("tempo_total_ms", 0)
                entry["classificacao"] = m.get("classificacao", {})
                entry["execucao"] = m.get("execucao", {})
            _estado_atual["missoes"][i] = entry
            return
    _estado_atual["missoes"].insert(0, entry)
    _estado_atual["missoes"] = _estado_atual["missoes"][:20]


def _agentes_ativos_from_payload(payload: dict) -> set[str]:
    """Extrai nomes de agentes com status up do payload /agentes do Zelador."""
    agentes = payload.get("agentes", {}) if isinstance(payload, dict) else {}
    if not isinstance(agentes, dict):
        return set()
    ativos: set[str] = set()
    for nome, info in agentes.items():
        if isinstance(info, dict) and info.get("status") == "up":
            ativos.add(str(nome).lower())
    return ativos


def _agentes_online_from_payload(payload: dict) -> int:
    """Extrai contagem de agentes vivos do payload /agentes do Zelador."""
    if not isinstance(payload, dict):
        return 0
    vivos = payload.get("agentes_vivos")
    if isinstance(vivos, int):
        return vivos
    return len(_agentes_ativos_from_payload(payload))


async def _get_zelador_agentes_cached() -> dict:
    """Obtém /agentes do Zelador com cache local de curto prazo."""
    global _zelador_cache_payload, _zelador_cache_ts

    agora = time.monotonic()
    if _zelador_cache_payload and (agora - _zelador_cache_ts) < _ZELADOR_CACHE_TTL:
        return _zelador_cache_payload

    async with httpx.AsyncClient(timeout=2.0) as c:
        r = await c.get("http://nexus-zelador:9002/agentes")
        payload = r.json() if r.status_code == 200 else {}

    if isinstance(payload, dict):
        _zelador_cache_payload = payload
        _zelador_cache_ts = time.monotonic()
        return payload
    return {}


def _modelo_healthcheck() -> str:
    """Seleciona o modelo usado nas checagens de saúde neurais."""
    modelo = os.getenv("FLYNN_HEALTHCHECK_MODEL", "mistral:7b")
    if isinstance(dna.get("cpf_modelo_inicial"), str):
        candidato = str(dna.get("cpf_modelo_inicial"))
        if not candidato.startswith("flynn-"):
            modelo = candidato
    return modelo


def _token_info(tokens: int) -> dict:
    """Describe token origin and cost semantics for mission responses."""
    local_mode = os.getenv("FLYNN_USE_OLLAMA_DIRECT", "true").strip().lower() in {"1", "true", "yes", "on"}
    origem = "ollama_local" if local_mode else "litellm_gateway"
    return {
        "tokens_total": int(tokens or 0),
        "origem": origem,
        "custo_estimado_usd": 0.0 if local_mode else None,
        "observacao": "Contagem de tokens não implica custo financeiro no modo local.",
    }


def _token_usage_info(resultado: dict) -> dict:
    """Return prompt/completion breakdown to explain token variability."""
    usage = resultado.get("token_usage", {}) if isinstance(resultado, dict) else {}
    if not isinstance(usage, dict):
        usage = {}
    return {
        "prompt_tokens": int(usage.get("prompt_tokens", 0) or 0),
        "completion_tokens": int(usage.get("completion_tokens", 0) or 0),
        "total_tokens": int(usage.get("total_tokens", 0) or 0),
    }


def _mensagem_resposta_ok(resposta: str) -> bool:
    """Valida a resposta mínima esperada de uma checagem neural."""
    texto = _normalizar_texto(resposta)
    return texto in {"ok", "sim", "yes", "true"} or texto.startswith("ok") or texto.startswith("sim")


async def _consultar_neuronio_health(spec: NeuronHealthSpec, timeout_seconds: float = 5.0) -> dict:
    """Executa uma checagem básica para um neurônio individual."""
    client = health_llm_client or llm_client
    if client is None:
        return {
            "id": spec.id,
            "nome": spec.nome,
            "status": "indisponivel",
            "detalhe": "cliente LLM não inicializado",
        }

    modelo = spec.modelo or _modelo_healthcheck()
    inicio = time.perf_counter()
    try:
        if health_llm_client is not None:
            ollama_host = os.getenv("OLLAMA_HOST", "http://host.docker.internal:11434")
            async with httpx.AsyncClient(timeout=timeout_seconds) as http:
                response = await http.post(
                    f"{ollama_host}/api/generate",
                    json={
                        "model": modelo,
                        "prompt": f"{spec.nome}: {spec.prompt}\nResponda apenas OK.",
                        "stream": False,
                        "options": {"temperature": 0, "num_predict": 2},
                    },
                )
                response.raise_for_status()
                texto = (response.json().get("response") or "").strip()
        else:
            resposta = await asyncio.wait_for(
                client.chat.completions.create(
                    model=modelo,
                    messages=[
                        {"role": "system", "content": "Responda apenas OK."},
                        {"role": "user", "content": f"{spec.nome}: {spec.prompt}"},
                    ],
                    max_tokens=4,
                    temperature=0,
                ),
                timeout=timeout_seconds,
            )
            texto = (resposta.choices[0].message.content or "").strip()
        tempo_ms = round((time.perf_counter() - inicio) * 1000, 2)
        if _mensagem_resposta_ok(texto):
            return {
                "id": spec.id,
                "nome": spec.nome,
                "status": "ok",
                "resposta": texto,
                "tempo_ms": tempo_ms,
                "modelo": modelo,
            }
        return {
            "id": spec.id,
            "nome": spec.nome,
            "status": "resposta_invalida",
            "resposta": texto,
            "tempo_ms": tempo_ms,
            "modelo": modelo,
        }
    except asyncio.TimeoutError:
        return {
            "id": spec.id,
            "nome": spec.nome,
            "status": "timeout",
            "detalhe": f"timeout após {timeout_seconds}s",
            "modelo": modelo,
        }
    except Exception as exc:
        detalhe = str(exc).strip() or exc.__class__.__name__
        return {
            "id": spec.id,
            "nome": spec.nome,
            "status": "erro",
            "detalhe": detalhe,
            "modelo": modelo,
        }


async def _avaliar_saude_neuronios(timeout_seconds: float = 5.0) -> dict:
    """Executa a verificação neural completa de Flynn."""
    resultados = await asyncio.gather(
        *(_consultar_neuronio_health(spec, timeout_seconds=timeout_seconds) for spec in NEURON_HEALTH_SPECS)
    )
    neuronios_ok = sum(1 for r in resultados if r.get("status") == "ok")
    todos_ok = neuronios_ok == len(NEURON_HEALTH_SPECS)
    return {
        "status": "ok" if todos_ok else "degradado",
        "neuronios_ok": neuronios_ok,
        "neuronios_total": len(NEURON_HEALTH_SPECS),
        "neuronios": resultados,
    }


async def _obter_saude_neuronios_cacheada(timeout_seconds: float = 5.0) -> dict:
    """Obtém a saúde dos neurônios com cache curto para evitar custo excessivo."""
    global _health_cache_payload, _health_cache_ts

    agora = time.monotonic()
    if _health_cache_payload and (agora - _health_cache_ts) < _HEALTH_CACHE_TTL:
        return _health_cache_payload

    payload = await _avaliar_saude_neuronios(timeout_seconds=timeout_seconds)
    _health_cache_payload = payload
    _health_cache_ts = time.monotonic()
    return payload


# ── Loop de consciência autônomo ───────────────────────────────────────────────
async def _loop_consciencia():
    logger.info("🔵 [Flynn] Loop de consciência autônomo iniciado.")
    while True:
        cfg = _ler_config()
        interval = cfg.get("interval_seconds", _DEFAULT_INTERVAL)
        enabled = cfg.get("enabled", True)

        logger.debug(f"[Flynn] Aguardando próximo ciclo em {interval}s ({interval//60}min)...")
        await asyncio.sleep(interval)

        if not enabled or _pausar_ciclo:
            logger.info("[Flynn] Ciclo desabilitado/pausado — pulando.")
            continue

        logger.info(f"[Flynn] ⏰ Despertando para ciclo autônomo (intervalo={interval}s).")
        _log_atividade("Ciclo autônomo iniciado.")
        try:
            prompt = (
                "Execute seu ciclo de consciência autônomo como Flynn, Criador da Grid. "
                "Avalie o estado do Nexus, consulte seu disco e identifique: "
                "1) Há algum agente ou serviço com problema? "
                "2) Qual é a próxima fase do roadmap e o que deve ser feito? "
                "3) Há melhorias a sugerir para os dashboards ou infraestrutura? "
                "Seja cirúrgico. Se não há urgência, confirme o estado e conclua."
            )
            resultado = await cpf_instance.executar(prompt)
            decisao = resultado.get("resposta", "")
            await na8_consciencia.registrar_decisao(decisao)
            _log_atividade(f"Ciclo concluído: {decisao}")
            logger.info(f"[Flynn] ✅ Ciclo autônomo concluído. Decisão: {decisao}")
        except Exception as e:
            logger.error(f"[Flynn] ❌ Erro no ciclo autônomo: {e}", exc_info=True)
            _log_atividade(f"Erro no ciclo: {e}")


# ── Lifespan ───────────────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    global dna, cpf_instance, qdrant_client, _ciclo_task, llm_client, health_llm_client, _cpf_keywords_catalog, _tarefas_estado

    logger.info("=" * 60)
    logger.info("🟦 FLYNN INICIALIZANDO — Criador da Grid despertando. [%s]", _boot_tag())
    logger.info("=" * 60)
    logger.info("=============================================================")
    logger.info("🟦 NEXUS AGENT INICIALIZANDO: flynn")
    logger.info("=============================================================")

    dna_path = Path(__file__).parent / "dna.yaml"
    with open(dna_path, encoding="utf-8") as f:
        dna = yaml.safe_load(f)
    logger.info(f"[Flynn] ✓ DNA carregado: name={dna['name']} subtipo={dna.get('subtipo')} qi={dna.get('qi_nivel')}")

    disc_path = Path(__file__).parent / "disc.yaml"
    if disc_path.exists():
        with open(disc_path, encoding="utf-8") as f:
            disc = yaml.safe_load(f)
        fases = disc.get("missao_primaria", {}).get("fases_pendentes", [])
        logger.info(f"[Flynn] ✓ Disco carregado: {len(fases)} fases pendentes")
        if fases:
            logger.info(f"[Flynn]   Próxima fase: {fases[0]}")
        _estado_atual["proxima_fase"] = fases[0] if fases else "Todas concluídas"

    qdrant_host = os.getenv("QDRANT_HOST", "http://localhost:6333")
    logger.info(f"[Flynn] Conectando ao Qdrant: {qdrant_host}")
    qdrant_client = QdrantClient(url=qdrant_host, timeout=10)
    na5_memoria.ensure_collection(qdrant_client)
    logger.info("[Flynn] ✓ Qdrant conectado — coleção akashico_flynn pronta.")

    _cpf_keywords_catalog = _inicializar_keywords_catalog()
    logger.info(
        "[Flynn] ✓ Base CPF carregada: deterministica=%s cognitiva=%s ambigua=%s",
        len(_cpf_keywords_catalog.get("categorias", {}).get("deterministica", [])),
        len(_cpf_keywords_catalog.get("categorias", {}).get("cognitiva", [])),
        len(_cpf_keywords_catalog.get("categorias", {}).get("ambigua", [])),
    )
    
    # Carregar cache de keywords determinísticas para O(1) lookup
    global _lock_missao
    _carregar_deterministic_keywords_set()
    _lock_missao = asyncio.Lock()
    logger.info("[Flynn] ✓ Cache de keywords determinísticas pronto (O(1) lookup)")
    logger.info("[Flynn] ✓ Lock de missões sequenciais inicializado")

    litellm_url = os.getenv("NEXUS_LITELLM_URL", os.getenv("LITELLM_URL", "http://host.docker.internal:11434"))
    litellm_key = os.getenv("LITELLM_MASTER_KEY", "")
    llm_client = AsyncOpenAI(base_url=f"{litellm_url}/v1", api_key=litellm_key)
    logger.info(f"[Flynn] ✓ Cliente LLM pronto: {litellm_url}")

    ollama_host = os.getenv("OLLAMA_HOST", "http://host.docker.internal:11434")
    health_llm_client = AsyncOpenAI(base_url=f"{ollama_host}/v1", api_key=os.getenv("OLLAMA_API_KEY", "ollama"))
    logger.info(f"[Flynn] ✓ Cliente de saúde pronto: {ollama_host}")

    langfuse = None
    pk = os.getenv("LANGFUSE_PUBLIC_KEY", "")
    sk = os.getenv("LANGFUSE_SECRET_KEY", "")
    host = os.getenv("LANGFUSE_HOST", "http://nexus-langfuse:3000")
    if pk and sk:
        langfuse = Langfuse(public_key=pk, secret_key=sk, host=host)
        logger.info(f"[Flynn] ✓ Langfuse conectado: {host}")
    else:
        logger.warning("[Flynn] ⚠ Langfuse sem chaves — tracing desabilitado.")

    cpf_instance = CPF(dna, qdrant_client, langfuse)
    logger.info(f"[Flynn] ✓ CPF (LangGraph) construído. Modelo: {dna.get('cpf_modelo_inicial')}")
    logger.info(f"[Flynn] Pipeline: NA8→NA7→NA5→[NA2,NA3,NA4,NA6]→NA1")
    logger.info("[system.init] ✓ DNA Lab: Calibrado (pessoa)")
    logger.info("[system.init] ✓ Disco: Mapeado (%s)", disc_path.as_posix())
    logger.info("[system.init] ✓ Qdrant: Conectado")
    logger.info("[system.init] ✓ CPF: Runtime ativo")

    # Carregar missões persistidas do disco (sobrevive a restarts)
    missoes_salvas = _carregar_missoes()
    if missoes_salvas:
        _estado_atual["missoes"] = missoes_salvas
        logger.info(f"[Flynn] ✓ {len(missoes_salvas)} missões carregadas do disco.")

    _tarefas_estado = _carregar_tarefas()
    if _tarefas_estado:
        logger.info(f"[Flynn] ✓ {len(_tarefas_estado)} tarefas carregadas do disco.")

    # Verificar checkpoint pendente
    if ckpt.existe():
        cp = ckpt.carregar()
        _estado_atual["checkpoint_disponivel"] = True
        _estado_atual["checkpoint_missao"] = cp.get("missao","")
        logger.info(f"[Flynn] 📌 Checkpoint pendente: '{cp.get('missao','')}'")

    cfg = _ler_config()
    interval = cfg.get("interval_seconds", _DEFAULT_INTERVAL)
    logger.info(f"[Flynn] ✓ Loop de consciência: {interval}s ({interval//60}min). Enabled={cfg.get('enabled',True)}")
    logger.info("=" * 60)
    logger.info("🟦 FLYNN ATIVO — Grid sob controle. API:8090 Painel:8091 [%s]", _boot_tag())
    logger.info("=" * 60)
    logger.info("=============================================================")
    logger.info("🟦 AGENTE ATIVO E VIGILANTE")
    logger.info("=============================================================")

    _ciclo_task = asyncio.create_task(_loop_consciencia())

    # Iniciar painel na porta 8091
    asyncio.create_task(_serve_panel())

    yield

    logger.info("[Flynn] Desligando — Grid em standby.")
    if _ciclo_task:
        _ciclo_task.cancel()


async def _serve_panel():
    """Sobe o painel Delphus na porta 8091 no mesmo processo."""
    from panel_app import panel_app
    access_log_enabled = os.getenv("NEXUS_UVICORN_ACCESS_LOG", "false").strip().lower() in {"1", "true", "yes", "on"}
    config = uvicorn.Config(panel_app, host="0.0.0.0", port=8091, log_level="warning", access_log=access_log_enabled)
    server = uvicorn.Server(config)
    logger.info("[Flynn] 🖥 Painel Delphus iniciando na porta 8091... [%s]", _boot_tag())
    await server.serve()


# ── FastAPI App ────────────────────────────────────────────────────────────────
app = FastAPI(
    title="Flynn — Nexus Construct",
    description="Clone Digital do Delphus. Construtor da Grid.",
    version="1.0.0",
    lifespan=lifespan,
)


# ── Models ─────────────────────────────────────────────────────────────────────
class MissaoRequest(BaseModel):
    descricao: str
    auto_executar: Optional[bool] = None
    tipo_acao: Optional[str] = None
    destino: Optional[str] = None
    comando: list[str] | str | None = None
    script_nome: Optional[str] = None
    script_conteudo: Optional[str] = None
    task_id: str | None = None
    parent_task_id: str | None = None
    root_task_id: str | None = None
    requested_by: str = "delphus"
    owned_by: str = "flynn"
    modo_operacional: Literal["normal", "autonomo_full"] = "normal"

class ScriptRequest(BaseModel):
    nome: str
    conteudo: str

class FasesConcluidas(BaseModel):
    fases: list[str]


class CpfKeywordAddRequest(BaseModel):
    categoria: Literal["deterministica", "cognitiva", "ambigua"]
    termos: list[str]
    origem: str = "flynn"
    observacao: str = ""


def _adicionar_termos_catalogo(
    catalogo: dict,
    categoria: Literal["deterministica", "cognitiva", "ambigua"],
    termos: list[str],
) -> list[str]:
    """Add terms to the catalog and return the normalized inserted terms."""
    catalogo.setdefault("categorias", {})
    catalogo["categorias"].setdefault(categoria, [])
    existentes = set(catalogo["categorias"][categoria])
    inseridos: list[str] = []
    for termo in termos:
        normalizado = _normalizar_texto(termo)
        if normalizado and normalizado not in existentes:
            catalogo["categorias"][categoria].append(normalizado)
            existentes.add(normalizado)
            inseridos.append(normalizado)
    return inseridos

class CicloConfig(BaseModel):
    interval_seconds: Optional[int] = None
    interval_minutes: Optional[int] = None
    enabled: Optional[bool] = None


class DelegacaoRequest(BaseModel):
    destino: str
    descricao: str
    contexto: str = ""


class HostExecRequest(BaseModel):
    comando: list[str] | str
    cwd: Optional[str] = None
    timeout_seconds: Optional[int] = 30


def _deve_criar_agente(missao: str, resposta: str) -> bool:
    texto_missao = (missao or "").lower()
    texto = f"{missao}\n{resposta}"

    if _missao_observabilidade(texto_missao):
        return False

    # "programa" tem precedencia sobre "agente" em frases mistas.
    if _deve_criar_programa(missao, resposta):
        return False

    return _texto_indica_criacao_agente(texto)


def _missao_observabilidade(texto_missao: str) -> bool:
    if not texto_missao.strip():
        return False

    gatilhos = [
        "check",
        "log",
        "logs",
        "status",
        "health",
        "saude",
        "diagnostico",
        "diagnóstico",
        "observabilidade",
        "monitor",
        "monitorar",
        "telemetria",
    ]
    return any(gatilho in texto_missao for gatilho in gatilhos)


def _carregar_playbook_observabilidade() -> dict:
    try:
        payload = yaml.safe_load(_OBS_PLAYBOOK_PATH.read_text(encoding="utf-8")) or {}
        return payload.get("scope", {}).get("observabilidade", {}) or {}
    except Exception as exc:
        logger.warning("[Flynn] Falha ao carregar operational_playbook.yaml: %s", exc)
        return {}


async def _executar_checagem_observabilidade_sync() -> dict:
    """Executa checks objetivos de health/log para retorno imediato no POST /missao."""

    observabilidade = _carregar_playbook_observabilidade()
    endpoint_specs = [str(item) for item in observabilidade.get("allowed_health_endpoints", [])]
    urls: list[str] = []
    for item in endpoint_specs:
        match = re.search(r"https?://[^\s)]+", item)
        if match:
            urls.append(match.group(0))

    async with httpx.AsyncClient(timeout=5.0) as client:
        endpoint_results: list[dict] = []
        for url in urls:
            try:
                response = await client.get(url)
                try:
                    body: dict | str = response.json()
                except Exception:
                    body = response.text[:300]
                endpoint_results.append(
                    {
                        "url": url,
                        "status_code": response.status_code,
                        "ok": response.status_code == 200,
                        "body": body,
                    }
                )
            except Exception as exc:
                endpoint_results.append({"url": url, "status_code": None, "ok": False, "error": str(exc)})

    zelador_payload = next(
        (
            item.get("body", {})
            for item in endpoint_results
            if item.get("url") == "http://founder-caretaker:9002/health" and isinstance(item.get("body"), dict)
        ),
        {},
    )
    zelador_infra_ok = str(zelador_payload.get("infraestrutura", "")).lower() == "saudavel"
    endpoints_ok = bool(endpoint_results) and all(item.get("ok", False) for item in endpoint_results)

    return {
        "status": "executado",
        "tipo": "observabilidade_sync",
        "ok": endpoints_ok or zelador_infra_ok,
        "health_checks": endpoint_results,
        "fallback_zelador": {
            "ok": zelador_infra_ok,
            "infraestrutura": zelador_payload.get("infraestrutura"),
            "servicos_up": zelador_payload.get("servicos_up"),
            "servicos_total": zelador_payload.get("servicos_total"),
        },
    }


def _deve_criar_programa(missao: str, resposta: str) -> bool:
    texto = f"{missao}\n{resposta}".lower()
    return any(
        gatilho in texto
        for gatilho in [
            "agente programa",
            "agente de programa",
            "programa de sistema",
            "novo programa",
            "programa novo",
            "criar programa",
            "faca um programa",
            "faça um programa",
            "governança do programa",
            "serviço novo",
            "servico novo",
        ]
    )


@dataclass(slots=True)
class CreationIntentClassification:
    """Classificacao de intencao de criacao entre pessoa/programa/nenhuma."""

    target_type: Literal["pessoa", "programa", "nenhuma"]
    confidence: float
    source: Literal["llm", "heuristica"]
    reason: str


def _classificar_intencao_criacao_heuristica(missao: str, resposta: str) -> CreationIntentClassification:
    """Classifica intencao por regras locais para manter resiliencia sem LLM."""

    if _missao_observabilidade((missao or "").lower()):
        return CreationIntentClassification(
            target_type="nenhuma",
            confidence=0.95,
            source="heuristica",
            reason="heuristica:missao_observabilidade",
        )

    if _deve_criar_programa(missao, resposta):
        return CreationIntentClassification(
            target_type="programa",
            confidence=0.82,
            source="heuristica",
            reason="heuristica:programa",
        )

    if _deve_criar_agente(missao, resposta):
        return CreationIntentClassification(
            target_type="pessoa",
            confidence=0.8,
            source="heuristica",
            reason="heuristica:pessoa",
        )

    return CreationIntentClassification(
        target_type="nenhuma",
        confidence=0.7,
        source="heuristica",
        reason="heuristica:nenhuma",
    )


def _extrair_intencao_criacao_do_texto(raw_text: str) -> tuple[str, float]:
    """Extrai (tipo, confianca) de resposta textual do classificador."""

    texto = str(raw_text or "").strip()
    if not texto:
        return "nenhuma", 0.0

    parsed: dict[str, Any] | None = None
    match_obj = re.search(r"\{.*\}", texto, flags=re.DOTALL)
    if match_obj:
        try:
            parsed = json.loads(match_obj.group(0))
        except Exception:
            parsed = None

    if isinstance(parsed, dict):
        target = _normalizar_texto(str(parsed.get("target_type") or parsed.get("tipo") or ""))
        confidence_raw = parsed.get("confidence", parsed.get("confianca", 0.0))
        try:
            confidence = float(confidence_raw)
        except Exception:
            confidence = 0.0
    else:
        target = _normalizar_texto(texto)
        confidence = 0.0

    if "programa" in target:
        return "programa", max(confidence, 0.5)
    if "pessoa" in target or "agente" in target:
        return "pessoa", max(confidence, 0.5)
    if "nenhuma" in target or "none" in target:
        return "nenhuma", max(confidence, 0.5)

    return "nenhuma", confidence


async def _classificar_intencao_criacao_llm(missao: str, resposta: str) -> CreationIntentClassification:
    """Usa LLM local para decidir se a criacao desejada eh pessoa ou programa."""

    texto = f"{missao}\n{resposta}".strip()
    if not texto:
        return CreationIntentClassification(
            target_type="nenhuma",
            confidence=0.0,
            source="llm",
            reason="llm:texto_vazio",
        )

    modelo = os.getenv("FLYNN_CREATION_INTENT_MODEL", "qwen2.5:7b")
    # Use host.docker.internal for Docker Desktop, fallback to localhost for direct execution
    ollama_host = os.getenv("OLLAMA_HOST", "http://host.docker.internal:11434")
    prompt = (
        "Classifique a intencao de criacao do pedido abaixo. "
        "Retorne JSON estrito com as chaves target_type e confidence. "
        "target_type deve ser apenas: pessoa, programa, nenhuma. "
        "confidence deve ser numero de 0 a 1. "
        f"Pedido:\n{texto[:2500]}"
    )

    async with httpx.AsyncClient(timeout=45.0) as client:
        response = await client.post(
            f"{ollama_host}/api/generate",
            json={
                "model": modelo,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0},
            },
        )
        response.raise_for_status()
        body = response.json()

    target_type, confidence = _extrair_intencao_criacao_do_texto(str(body.get("response", "")))
    if target_type not in {"pessoa", "programa", "nenhuma"}:
        target_type = "nenhuma"

    return CreationIntentClassification(
        target_type=target_type,
        confidence=max(0.0, min(1.0, confidence)),
        source="llm",
        reason="llm:classificacao_intencao",
    )


async def _detectar_intencao_criacao(missao: str, resposta: str) -> CreationIntentClassification:
    """Resolve intencao de criacao com prioridade para LLM e fallback heuristico."""

    heuristica = _classificar_intencao_criacao_heuristica(missao, resposta)
    try:
        llm = await _classificar_intencao_criacao_llm(missao, resposta)
    except Exception as exc:
        logger.warning("[Flynn] Classificacao de criacao via LLM falhou: %s", exc)
        return heuristica

    if llm.target_type in {"pessoa", "programa"}:
        return llm

    if heuristica.target_type in {"pessoa", "programa"}:
        return heuristica

    return llm


async def _executar_checklist_cli(
    modo: str,
    tipo: Optional[str] = None,
    timeout: float = 5.0,
    validate_purpose: bool = False,
    nome: str = "AgentePreflight",
    proposito: str = "Validar prontidão de criação de agente no Nexus",
    contexto: str = "preflight",
) -> dict:
    """Executa o checklist operacional local e retorna resultado normalizado."""
    script_candidates = [
        project_root / "tools" / "nx_agent_creation_checklist.py",
        Path(__file__).parent / "tools" / "nx_agent_creation_checklist.py",
        Path("/app/tools/nx_agent_creation_checklist.py"),
        Path("/tools/nx_agent_creation_checklist.py"),
    ]
    script_path = next((candidate for candidate in script_candidates if candidate.exists()), None)
    if script_path is None:
        return {
            "ok": False,
            "status": "checklist_ausente",
            "erro": "Script não encontrado em paths candidatos",
            "candidatos": [str(candidate) for candidate in script_candidates],
        }

    cmd = [
        sys.executable,
        str(script_path),
        "--modo",
        modo,
        "--timeout",
        str(timeout),
        "--format",
        "json",
    ]
    if modo == "criacao" and tipo:
        cmd.extend(["--tipo", tipo])
    if validate_purpose:
        cmd.append("--validate-purpose")
        cmd.extend(["--nome", nome, "--proposito", proposito, "--contexto", contexto])

    try:
        env = os.environ.copy()
        env.setdefault("FLYNN_URL", "http://localhost:8090")
        env.setdefault("ARQUITETO_URL", "http://nexus-arquiteto:8100")
        env.setdefault("ORACULO_URL", "http://nexus-oraculo:8101")
        env.setdefault("ZELADOR_URL", "http://nexus-zelador:9002")
        env.setdefault("DEM_URL", "http://nexus-dem:8114")

        proc = await asyncio.create_subprocess_exec(
            *cmd,
            cwd=str(project_root),
            env=env,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=max(20.0, timeout * 8))
        out_text = (stdout or b"").decode("utf-8", errors="replace").strip()
        err_text = (stderr or b"").decode("utf-8", errors="replace").strip()

        payload = None
        if out_text:
            try:
                payload = json.loads(out_text)
            except Exception:
                payload = None

        return {
            "ok": proc.returncode == 0,
            "exit_code": proc.returncode,
            "payload": payload,
            "stdout": out_text,
            "stderr": err_text,
            "command": " ".join(shlex.quote(p) for p in cmd),
        }
    except asyncio.TimeoutError:
        return {
            "ok": False,
            "status": "checklist_timeout",
            "erro": "Timeout executando checklist",
            "command": " ".join(shlex.quote(p) for p in cmd),
        }
    except Exception as exc:
        return {
            "ok": False,
            "status": "checklist_erro_execucao",
            "erro": str(exc),
            "command": " ".join(shlex.quote(p) for p in cmd),
        }


async def _executar_monitor_travamentos_cli(
    lookback_minutes: int = 30,
    stall_minutes: int = 10,
    follow: bool = False,
    interval_seconds: int = 30,
    containers: Optional[list[str]] = None,
) -> dict:
    """Executa o monitor local de travamentos do fluxo de criação."""
    script_candidates = [
        project_root / "scripts" / "temp_tools" / "monitor_creation_flow.py",
        Path(__file__).parent / "scripts" / "temp_tools" / "monitor_creation_flow.py",
        Path("/app/scripts/temp_tools/monitor_creation_flow.py"),
        Path("/scripts/temp_tools/monitor_creation_flow.py"),
    ]
    script_path = next((candidate for candidate in script_candidates if candidate.exists()), None)
    if script_path is None:
        return {
            "ok": False,
            "status": "monitor_ausente",
            "erro": "Script de monitoramento não encontrado em paths candidatos",
            "candidatos": [str(candidate) for candidate in script_candidates],
        }

    cmd = [
        sys.executable,
        str(script_path),
        "--lookback-minutes",
        str(lookback_minutes),
        "--stall-minutes",
        str(stall_minutes),
        "--interval-seconds",
        str(interval_seconds),
    ]
    if containers:
        cmd.append("--containers")
        cmd.extend(containers)
    if follow:
        cmd.append("--follow")

    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            cwd=str(project_root),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=60.0)
        out_text = (stdout or b"").decode("utf-8", errors="replace").strip()
        err_text = (stderr or b"").decode("utf-8", errors="replace").strip()

        return {
            "ok": proc.returncode == 0,
            "exit_code": proc.returncode,
            "report": out_text,
            "stderr": err_text,
            "command": " ".join(shlex.quote(p) for p in cmd),
        }
    except asyncio.TimeoutError:
        return {
            "ok": False,
            "status": "monitor_timeout",
            "erro": "Timeout executando monitor de travamentos",
            "command": " ".join(shlex.quote(p) for p in cmd),
        }
    except Exception as exc:
        return {
            "ok": False,
            "status": "monitor_erro_execucao",
            "erro": str(exc),
            "command": " ".join(shlex.quote(p) for p in cmd),
        }


def _extrair_porta(texto: str, padrao: int = 0) -> int:
    import re

    match = re.search(r"\b(\d{4,5})\b", texto)
    if match:
        try:
            return int(match.group(1))
        except Exception:
            return padrao
    return padrao


def _extrair_nome_agente_pessoa(missao: str, resposta: str) -> str:
    """Extrai nome do agente pessoa a partir de padrões linguísticos comuns."""

    texto = f"{missao}\n{resposta}"
    if not texto.strip():
        return "AgenteTeste"

    padroes = [
        r"(?:agente\s+pessoa\s+)?chamad[oa]\s+([A-Za-z][A-Za-z0-9_-]{1,63})",
        r"nome\s*[:=]\s*([A-Za-z][A-Za-z0-9_-]{1,63})",
        r"agente\s+pessoa\s+([A-Za-z][A-Za-z0-9_-]{1,63})",
        r"agente\s+([A-Za-z][A-Za-z0-9_-]{1,63})",
    ]
    stopwords = {
        "de",
        "do",
        "da",
        "um",
        "uma",
        "novo",
        "nova",
        "programa",
        "sistema",
        "teste",
        "pessoa",
    }

    for padrao in padroes:
        match = re.search(padrao, texto, flags=re.IGNORECASE)
        if not match:
            continue
        nome = match.group(1).strip()
        if not nome or nome.lower() in stopwords:
            continue
        return nome

    match_nome_legado = re.search(r"\b(agente(?:teste|test|dna)[a-z0-9_-]*)\b", texto, flags=re.IGNORECASE)
    if match_nome_legado:
        raw_nome = match_nome_legado.group(1)
        return raw_nome[0].upper() + raw_nome[1:]

    return "AgenteTeste"


def _montar_payload_criacao(missao: str, resposta: str) -> dict:
    texto = f"{missao}\n{resposta}"
    nome = _extrair_nome_agente_pessoa(missao, resposta)

    proposito = "Verificar integridade dos dados biológicos."
    for marcador in ["Missão:", "Missao:", "Objetivo:"]:
        if marcador.lower() in texto.lower():
            try:
                parte = texto.split(marcador, 1)[1].strip()
                linha = parte.splitlines()[0].strip()
                if linha:
                    proposito = linha.strip("-• ")
                    break
            except Exception:
                pass

    porta = _extrair_porta(missao, 0)

    return {
        "nome": nome,
        "tipo": "pessoa",
        "proposito": proposito,
        "contexto": texto[:2000],
        "porta": porta,
        "qi_nivel": "baixo",
        "qe_nivel": "medio",
        "criatividade": "media",
        "missoes_especializadas": ["integridade", "autenticidade"],
    }


# ── Bloco 2: Contrato único de payload de criação ─────────────────────────────

@dataclass(slots=True)
class CreationPayload:
    """Contrato canônico para criação de qualquer tipo de agente."""
    nome: str
    tipo: Literal["pessoa", "programa"]
    proposito: str
    porta: int
    contexto: str = ""
    qi_nivel: str = "baixo"
    qe_nivel: str = "medio"
    criatividade: str = "media"
    missoes_especializadas: list[str] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.missoes_especializadas is None:
            self.missoes_especializadas = []
        # Garante nome com inicial maiúscula e sem espaços
        self.nome = re.sub(r"[^A-Za-z0-9_-]", "", self.nome.strip()) or "AgenteAuto"
        if self.nome and self.nome[0].isdigit():
            self.nome = "A" + self.nome

    def as_dict(self) -> dict:
        return {
            "nome": self.nome,
            "tipo": self.tipo,
            "proposito": self.proposito,
            "porta": self.porta,
            "contexto": self.contexto[:2000],
            "qi_nivel": self.qi_nivel,
            "qe_nivel": self.qe_nivel,
            "criatividade": self.criatividade,
            "missoes_especializadas": self.missoes_especializadas,
        }


def _faixa_portas_por_tipo(tipo: str) -> tuple[int, int]:
    """Retorna a faixa de portas permitida por tipo de agente."""
    if tipo == "programa":
        return _PORTA_PROGRAMA_MIN, _PORTA_PROGRAMA_MAX
    return _PORTA_PESSOA_MIN, _PORTA_PESSOA_MAX


def _porta_na_faixa_tipo(tipo: str, porta: int) -> bool:
    """Valida se a porta está na faixa esperada para o tipo informado."""
    minimo, maximo = _faixa_portas_por_tipo(tipo)
    return minimo <= porta <= maximo


def _alocar_porta_segura(tipo: str, agentes_conhecidos: dict | None = None) -> int:
    """Aloca a próxima porta disponível na faixa específica do tipo."""
    portas_em_uso: set[int] = set(_PORTAS_RESERVADAS)
    if isinstance(agentes_conhecidos, dict):
        for info in agentes_conhecidos.get("agentes", {}).values():
            if isinstance(info, dict):
                url = info.get("url", "")
                m = re.search(r":(\d+)", url)
                if m:
                    try:
                        portas_em_uso.add(int(m.group(1)))
                    except ValueError:
                        pass
    porta_min, porta_max = _faixa_portas_por_tipo(tipo)
    for porta in range(porta_min, porta_max + 1):
        if porta not in portas_em_uso:
            return porta
    return porta_max  # fallback


def _montar_payload_por_tipo(
    tipo: Literal["pessoa", "programa"],
    missao: str,
    resposta: str,
    agentes_conhecidos: dict | None = None,
) -> CreationPayload:
    """Monta o payload canônico para pessoa ou programa com defaults e validação."""
    texto = f"{missao}\n{resposta}"
    porta_extraida = _extrair_porta(missao, 0)
    porta = (
        porta_extraida
        if (_porta_na_faixa_tipo(tipo, porta_extraida) and porta_extraida not in _PORTAS_RESERVADAS)
        else _alocar_porta_segura(tipo, agentes_conhecidos)
    )

    if tipo == "programa":
        nome = _extrair_nome_programa(missao, resposta)
        proposito = _extrair_proposito(texto, fallback="Executar lógica de sistema autônoma.")
        return CreationPayload(
            nome=nome,
            tipo="programa",
            proposito=proposito,
            porta=porta,
            contexto=texto[:2000],
            qi_nivel="medio",
            qe_nivel="baixo",
            criatividade="baixa",
            missoes_especializadas=["sistema", "automacao"],
        )
    else:
        nome = _extrair_nome_agente_pessoa(missao, resposta)
        proposito = _extrair_proposito(texto, fallback="Verificar integridade dos dados biológicos.")
        return CreationPayload(
            nome=nome,
            tipo="pessoa",
            proposito=proposito,
            porta=porta,
            contexto=texto[:2000],
            qi_nivel="baixo",
            qe_nivel="medio",
            criatividade="media",
            missoes_especializadas=["integridade", "autenticidade"],
        )


def _extrair_proposito(texto: str, fallback: str) -> str:
    for marcador in ["Missão:", "Missao:", "Objetivo:", "Propósito:", "Proposito:"]:
        if marcador.lower() in texto.lower():
            try:
                parte = texto.split(marcador, 1)[1].strip()
                linha = parte.splitlines()[0].strip()
                if linha:
                    return linha.strip("-• ")
            except Exception:
                pass
    return fallback


def _extrair_nome_programa(missao: str, resposta: str) -> str:
    """Extrai nome do programa a partir de padrões linguísticos comuns."""
    texto = f"{missao}\n{resposta}"
    padroes = [
        r"programa\s+chamad[oa]\s+([A-Za-z][A-Za-z0-9_-]{1,63})",
        r"nome\s*[:=]\s*([A-Za-z][A-Za-z0-9_-]{1,63})",
        r"programa\s+([A-Za-z][A-Za-z0-9_-]{1,63})",
        r"cri[ae].*programa.*?([A-Za-z][A-Za-z0-9_-]{3,63})",
    ]
    stopwords = {"de", "do", "da", "um", "uma", "novo", "nova", "sistema", "teste", "agente"}
    for padrao in padroes:
        m = re.search(padrao, texto, flags=re.IGNORECASE)
        if m:
            nome = m.group(1).strip()
            if nome and nome.lower() not in stopwords:
                return nome[0].upper() + nome[1:]
    return "ProgramaSistemaAuto"


# ── Bloco 4: Guardrails de autonomia ─────────────────────────────────────────

def _validar_guardrails_criacao(
    nome: str,
    proposito: str,
    mission_id: str,
    agentes_conhecidos: dict | None = None,
) -> tuple[bool, str | None, dict | None]:
    """
    Valida políticas de criação autônoma. Retorna (ok, motivo_bloqueio, resultado_idempotente).
    resultado_idempotente != None significa que a missão já foi processada com sucesso → retornar cache.
    """
    agora = time.time()

    # Idempotência: missão já processada com sucesso
    if mission_id and mission_id in _criacao_idempotencia:
        return True, None, _criacao_idempotencia[mission_id]

    # Rate limit: max N criações por janela
    criações_na_janela = [
        e for e in _criacao_historico
        if (agora - e["ts"]) < _CRIACAO_JANELA_SEGUNDOS
    ]
    if len(criações_na_janela) >= _CRIACAO_MAX_POR_JANELA:
        return False, (
            f"Rate limit: {_CRIACAO_MAX_POR_JANELA} criações já realizadas na última "
            f"{_CRIACAO_JANELA_SEGUNDOS // 60} min."
        ), None

    # Nome único: verificar no Zelador
    if isinstance(agentes_conhecidos, dict):
        nomes_ativos = {k.lower() for k in agentes_conhecidos.get("agentes", {}).keys()}
        nome_normalizado = re.sub(r"[^a-z0-9_-]", "", nome.lower())
        if nome_normalizado in nomes_ativos:
            return False, f"Nome '{nome}' já está em uso por agente ativo.", None

    # Duplicata por propósito: propósito muito similar a uma criação recente
    proposito_lower = proposito.lower()[:80]
    for entrada in criações_na_janela:
        if entrada["proposito"].lower()[:80] == proposito_lower:
            return False, (
                f"Criação bloqueada: propósito idêntico ao agente '{entrada['nome']}' "
                f"criado {int(agora - entrada['ts'])}s atrás."
            ), None

    return True, None, None


def _registrar_criacao_historico(nome: str, proposito: str, mission_id: str) -> None:
    _criacao_historico.append({
        "ts": time.time(),
        "nome": nome,
        "proposito": proposito,
        "mission_id": mission_id,
    })


def _registrar_idempotencia(mission_id: str, resultado: dict) -> None:
    if mission_id:
        _criacao_idempotencia[mission_id] = resultado


# ── Bloco 3 + 6: Orquestração completa Arquiteto → Zelador → health polling ──

async def _executar_criacao_completa(
    payload: CreationPayload,
    mission_id: str,
    task_context: dict | None = None,
) -> dict[str, Any]:
    """
    Pipeline completo de criação autônoma:
    1. Arquiteto /criar-agente  → gera arquivos
    2. Zelador  /implantar-agente → builda + sobe container
    3. Polling  /health do novo agente
    Critério de sucesso: todos 3 ok.
    """
    tc = task_context or {}
    child_task_id = tc.get("child_task_id")
    parent_task_id = tc.get("parent_task_id")
    root_task_id = tc.get("root_task_id")

    resultado: dict[str, Any] = {
        "nome": payload.nome,
        "tipo": payload.tipo,
        "porta": payload.porta,
        "mission_id": mission_id,
        "etapas": {},
        "criterios": {"arquivos_gerados": False, "container_up": False, "health_ok": False},
        "status": "falha",
    }

    # Etapa 1: Arquiteto /criar-agente
    try:
        resp_arq = await delegar_criar_agente(
            nome=payload.nome,
            tipo=payload.tipo,
            proposito=payload.proposito,
            porta=payload.porta,
            contexto=payload.contexto,
            qi_nivel=payload.qi_nivel,
            qe_nivel=payload.qe_nivel,
            criatividade=payload.criatividade,
            missoes_especializadas=payload.missoes_especializadas,
            task_id=child_task_id,
            parent_task_id=parent_task_id,
            root_task_id=root_task_id,
            requested_by="flynn",
            owned_by="arquiteto",
        )
        resultado["etapas"]["arquiteto"] = resp_arq
        arquivos_ok = resp_arq.get("ok", False)
        resultado["criterios"]["arquivos_gerados"] = arquivos_ok
        logger.info(
            "[Flynn] Criação etapa1/arquiteto: nome=%s ok=%s status_code=%s",
            payload.nome, arquivos_ok, resp_arq.get("status_code"),
        )
    except Exception as exc:
        logger.warning("[Flynn] Falha etapa1/arquiteto para '%s': %s", payload.nome, exc)
        resultado["etapas"]["arquiteto"] = {"ok": False, "erro": str(exc)}
        resultado["motivo_falha"] = f"Arquiteto indisponível: {exc}"
        return resultado

    if not arquivos_ok:
        resultado["motivo_falha"] = "Arquiteto retornou status não-OK ao gerar arquivos."
        return resultado

    # Etapa 2: Zelador /implantar-agente
    try:
        resp_zel = await delegar_implantar_agente(
            nome=payload.nome,
            tipo=payload.tipo,
            porta=payload.porta,
        )
        resultado["etapas"]["zelador"] = resp_zel
        container_ok = resp_zel.get("ok", False)
        resultado["criterios"]["container_up"] = container_ok
        logger.info(
            "[Flynn] Criação etapa2/zelador: nome=%s ok=%s status_code=%s",
            payload.nome, container_ok, resp_zel.get("status_code"),
        )
    except Exception as exc:
        logger.warning("[Flynn] Falha etapa2/zelador para '%s': %s", payload.nome, exc)
        resultado["etapas"]["zelador"] = {"ok": False, "erro": str(exc)}
        resultado["motivo_falha"] = f"Zelador indisponível: {exc}"
        return resultado

    if not container_ok:
        resultado["motivo_falha"] = "Zelador retornou status não-OK ao implantar container."
        return resultado

    # Etapa 3: Polling /health do novo agente
    health_timeout = float(os.getenv("FLYNN_CRIACAO_HEALTH_TIMEOUT", "90"))
    try:
        resp_health = await aguardar_health_agente(
            nome=payload.nome,
            porta=payload.porta,
            timeout=health_timeout,
        )
        resultado["etapas"]["health"] = resp_health
        health_ok = resp_health.get("ok", False)
        resultado["criterios"]["health_ok"] = health_ok
        logger.info(
            "[Flynn] Criação etapa3/health: nome=%s ok=%s tentativas=%s elapsed=%ss",
            payload.nome, health_ok,
            resp_health.get("tentativas"), resp_health.get("elapsed_s"),
        )
    except Exception as exc:
        logger.warning("[Flynn] Falha etapa3/health para '%s': %s", payload.nome, exc)
        resultado["etapas"]["health"] = {"ok": False, "erro": str(exc)}
        resultado["criterios"]["health_ok"] = False

    # Critério de sucesso composto
    criterios = resultado["criterios"]
    if criterios["arquivos_gerados"] and criterios["container_up"] and criterios["health_ok"]:
        resultado["status"] = "sucesso"
        _registrar_criacao_historico(payload.nome, payload.proposito, mission_id)
        _registrar_idempotencia(mission_id, resultado)
        logger.info(
            "[Flynn] ✅ Agente '%s' criado com todos os critérios de sucesso. porta=%s",
            payload.nome, payload.porta,
        )
    else:
        resultado["status"] = "parcial" if any(criterios.values()) else "falha"
        resultado.setdefault("motivo_falha", f"Critérios não satisfeitos: {criterios}")
        logger.warning(
            "[Flynn] ⚠️ Criação de '%s' incompleta: criterios=%s",
            payload.nome, criterios,
        )

    return resultado


# ── Endpoints ──────────────────────────────────────────────────────────────────

@app.get("/health")
async def health(neuron_timeout_seconds: float = 12.0):
    disc_path = Path(__file__).parent / "disc.yaml"
    fases_pendentes = 0
    proxima_fase = "desconhecida"
    if disc_path.exists():
        with open(disc_path, encoding="utf-8") as f:
            disc = yaml.safe_load(f) or {}
        pendentes = disc.get("missao_primaria", {}).get("fases_pendentes", [])
        fases_pendentes = len(pendentes)
        proxima_fase = pendentes[0] if pendentes else "Todas concluidas"
    cfg = _ler_config()
    # Contar agentes online via Zelador
    agentes_online = 0
    try:
        agentes_payload = await _get_zelador_agentes_cached()
        agentes_online = _agentes_online_from_payload(agentes_payload)
    except Exception:
        pass

    neuronios_health = await _obter_saude_neuronios_cacheada(timeout_seconds=neuron_timeout_seconds)
    neuronios = neuronios_health.get("neuronios", []) if isinstance(neuronios_health, dict) else []
    neuronios_ok = int(neuronios_health.get("neuronios_ok", 0)) if isinstance(neuronios_health, dict) else 0
    neuronios_total = int(neuronios_health.get("neuronios_total", len(NEURON_HEALTH_SPECS))) if isinstance(neuronios_health, dict) else len(NEURON_HEALTH_SPECS)
    neuronios_status = neuronios_health.get("status", "degradado") if isinstance(neuronios_health, dict) else "degradado"

    status_ok = neuronios_status == "ok"
    return {
        "status": "vivo" if status_ok else "degradado",
        "agente": "flynn",
        "subtipo": "clone_digital",
        "status_operacional": "ok" if status_ok else "degradado",
        "fases_pendentes": fases_pendentes,
        "proxima_fase": proxima_fase,
        "ciclo_interval_seconds": cfg.get("interval_seconds", _DEFAULT_INTERVAL),
        "ciclo_enabled": cfg.get("enabled", True),
        "em_execucao": _estado_atual["em_execucao"],
        "agentes_online": agentes_online,
        "neuronios_ok": neuronios_ok,
        "neuronios_total": neuronios_total,
        "neuronios": neuronios,
        "timestamp": datetime.now().isoformat(),
    }


@app.get("/validar-saude-sistema")
async def validar_saude_sistema(timeout_seconds: float = 5.0):
    """Executa checklist em modo saúde do sistema e retorna diagnóstico consolidado."""
    resultado = await _executar_checklist_cli(
        modo="saude-sistema",
        timeout=timeout_seconds,
    )
    payload = resultado.get("payload") if isinstance(resultado, dict) else None
    if isinstance(payload, dict):
        return JSONResponse({
            "status": "ok" if payload.get("system_healthy") else "degradado",
            "checklist": payload,
            "meta": {
                "exit_code": resultado.get("exit_code"),
                "command": resultado.get("command"),
            },
        })

    return JSONResponse({
        "status": "erro_checklist",
        "detalhes": resultado,
    }, status_code=500)


@app.get("/cpf/keywords")
async def cpf_keywords():
    """Return the current CPF keyword catalog."""
    return JSONResponse({"status": "ok", "catalogo": _cpf_keywords_catalog})


@app.post("/cpf/keywords")
async def adicionar_cpf_keywords(req: CpfKeywordAddRequest):
    """Allow agents to add new keyword terms to the CPF catalog."""
    global _cpf_keywords_catalog

    novos = _adicionar_termos_catalogo(_cpf_keywords_catalog, req.categoria, req.termos)
    _cpf_keywords_catalog = _normalizar_catalogo(_cpf_keywords_catalog)
    _salvar_cpf_keywords_runtime(_cpf_keywords_catalog)
    await _persistir_cpf_keywords_obsidian(_cpf_keywords_catalog, req.origem, novos, req.categoria)

    return JSONResponse(
        {
            "status": "ok",
            "categoria": req.categoria,
            "termos_adicionados": novos,
            "total_categoria": len(_cpf_keywords_catalog.get("categorias", {}).get(req.categoria, [])),
            "catalogo": _cpf_keywords_catalog,
        }
    )


@app.get("/monitor/travamentos")
async def monitor_travamentos(
    lookback_minutes: int = 30,
    stall_minutes: int = 10,
    interval_seconds: int = 30,
):
    """Executa o monitor de travamentos do fluxo Flynn -> Arquiteto -> Oráculo -> Zelador."""
    resultado = await _executar_monitor_travamentos_cli(
        lookback_minutes=lookback_minutes,
        stall_minutes=stall_minutes,
        interval_seconds=interval_seconds,
        follow=False,
    )
    if resultado.get("status") in {"monitor_ausente", "monitor_timeout", "monitor_erro_execucao"}:
        return JSONResponse({
            "status": "erro_monitor",
            "monitor": resultado,
        }, status_code=500)

    return JSONResponse({
        "status": "ok" if resultado.get("ok") else "travamento_detectado",
        "monitor": resultado,
    })


@app.get("/missao/classificar")
async def classificar_missao(descricao: str):
    """Classifica deterministicamente se a missão exige LLM."""
    classificacao = await _classificar_missao_com_fallback(descricao)
    workflow_candidates = [] if FORCE_COGNITIVE_MODE else [workflow_match_to_dict(match) for match in match_workflows(descricao, limit=5)]
    return JSONResponse(
        {
            "status": "ok",
            "classificacao": {
                "mission_class": classificacao.mission_class,
                "llm_required": classificacao.llm_required,
                "required_neurons": classificacao.required_neurons,
                "confidence": classificacao.confidence,
                "score": classificacao.score,
                "reason_codes": classificacao.reason_codes,
            },
            "workflow_candidates": workflow_candidates,
        }
    )


@app.get("/workflows")
async def listar_workflows(scope: str | None = None, workflow_class: str | None = None):
    """Lista o catálogo formal de workflows do Nexus."""

    workflows = list_workflows(scope=scope, workflow_class=workflow_class)
    return JSONResponse(
        {
            "status": "ok",
            "summary": workflow_catalog_summary(),
            "workflows": [workflow_to_dict(workflow) for workflow in workflows],
        }
    )


@app.get("/workflows/match")
async def procurar_workflows(descricao: str, limit: int = 5):
    """Retorna workflows candidatos a partir de texto livre."""

    matches = [] if FORCE_COGNITIVE_MODE else [workflow_match_to_dict(match) for match in match_workflows(descricao, limit=limit)]
    return JSONResponse(
        {
            "status": "ok",
            "descricao": descricao,
            "matches": matches,
        }
    )


@app.post("/missao")
async def receber_missao(req: MissaoRequest):
    global _missao_em_execucao, _fila_missoes
    
    # Verificar se há missão em execução
    if not req.descricao or len(req.descricao.strip()) < 3:
        raise HTTPException(status_code=400, detail="Missão inválida.")
    
    async with _lock_missao:
        # Se houver missão em execução, enfileirar a nova
        if _missao_em_execucao is not None:
            mid = f"ML-{len(_estado_atual['missoes'])+len(_fila_missoes)+1:03d}"
            task_context = build_task_context(
                mission_id=mid,
                requested_by=req.requested_by,
                owned_by=req.owned_by,
                incoming_task_id=req.task_id,
                incoming_parent_task_id=req.parent_task_id,
                incoming_root_task_id=req.root_task_id,
            )
            task_record = build_task_record(
                task_context=task_context,
                title=f"Missão Flynn {mid}",
                description=req.descricao,
                status="pending",
                priority="media",
                current_role="leader",
                acceptance_criteria=["missão processada e resposta registrada"],
                evidence=[{"type": "log", "reference": f"missao:{mid}"}],
                summary="Missão enfileirada",
                status_note="pending",
                next_action="aguardar liberação da fila",
            )
            _registrar_tarefa(task_record)
            _fila_missoes.append({
                "id": mid,
                "descricao": req.descricao,
                "tipo_acao": req.tipo_acao,
                "destino": req.destino,
                "comando": req.comando,
                "script_nome": req.script_nome,
                "script_conteudo": req.script_conteudo,
                "auto_executar": req.auto_executar,
                "task_context": task_context,
            })
            logger.info(
                f"[Flynn] ⏳ Missão [{mid}] enfileirada (fila: {len(_fila_missoes)}). "
                f"Aguardando conclusão de [{_missao_em_execucao}]"
            )
            _log_atividade(f"Missão enfileirada (posição {len(_fila_missoes)} na fila)")
            logger.info(
                "[API-Flynn] [DONE] api_id=%s task_id=%s parent_task_id=%s pipeline=%s tempo_ms=%s status=%s",
                mid,
                task_context.get("task_id", "-"),
                task_context.get("parent_task_id", "-"),
                "fila",
                0,
                "enfileirada",
            )
            logger.info("=============================================================")
            logger.info("🏁 FIM DA MISSAO")
            logger.info("=============================================================")
            logger.info("[API-Flynn] [TRACE] api_id=%s", mid)
            return JSONResponse({
                "status": "enfileirada",
                "missao_id": mid,
                "fila_posicao": len(_fila_missoes),
                "missao_ativa": _missao_em_execucao,
                "task_context": task_context,
            }, status_code=202)
        
        # Nenhuma missão em execução: iniciar nova
        mid = f"ML-{len(_estado_atual['missoes'])+1:03d}"
        _missao_em_execucao = mid

    task_context = build_task_context(
        mission_id=mid,
        requested_by=req.requested_by,
        owned_by=req.owned_by,
        incoming_task_id=req.task_id,
        incoming_parent_task_id=req.parent_task_id,
        incoming_root_task_id=req.root_task_id,
    )
    task_record = build_task_record(
        task_context=task_context,
        title=f"Missão Flynn {mid}",
        description=req.descricao,
        status="in_progress",
        priority="media",
        current_role="leader",
        acceptance_criteria=["missão processada e resposta registrada"],
        evidence=[{"type": "log", "reference": f"missao:{mid}"}],
        summary="Missão iniciada",
        status_note="in_progress",
        next_action="executar pipeline da missão",
    )
    _registrar_tarefa(task_record)
    await _atualizar_disc_work(task_context, "in_progress")

    logger.info("=============================================================")
    logger.info("🚀 INICIO DA MISSAO")
    logger.info("=============================================================")
    logger.info("[API-Flynn] [TRACE] api_id=%s", mid)
    logger.info(
        "[API-Flynn] [REQ] api_id=%s task_id=%s parent_task_id=%s classe=%s pipeline=%s prioridade=%s missao=\"%s\"",
        mid,
        task_context.get("task_id", "-"),
        task_context.get("parent_task_id", "-"),
        "em-classificacao",
        "pendente",
        "n/a",
        " ".join((req.descricao or "").split())[:240],
    )
    logger.info("[MISSION.TEXT] MISSAO_INTEGRAL_BEGIN")
    for linha in req.descricao.splitlines() or [req.descricao]:
        logger.info(linha)
    logger.info("[MISSION.TEXT] MISSAO_INTEGRAL_END")

    # Isola o output do modal por missão: evita misturar logs de NAs da execução anterior.
    try:
        from na_bus import clear as clear_na_bus
        clear_na_bus()
    except Exception:
        pass

    logger.info(f"[Flynn] 📩 Nova missão recebida [{mid}]: '{req.descricao}' [{_boot_tag()}]")
    _log_atividade(f"Missão [{mid}]: {req.descricao}")
    _registrar_missao(mid, req.descricao, "progress")
    _estado_atual["missao_atual"] = req.descricao
    _estado_atual["em_execucao"] = True

    classificacao = await _classificar_missao_com_fallback(req.descricao)
    missao_start_perf = time.perf_counter()

    deterministic_fast_mode = (
        classificacao.mission_class == "deterministica"
        and not req.tipo_acao
        and not req.destino
        and not req.comando
        and not req.script_nome
        and not req.script_conteudo
    )
    neuronios_efetivos = ["na7", "na2", "na1"] if deterministic_fast_mode else list(classificacao.required_neurons)

    # Log verboso: classificação determinística + neurônios a usar
    logger.info(
        "[Flynn] Classificação: class=%s | effective_neurons=%s | required_neurons=%s | confidence=%.2f | score=%d | codes=%s",
        classificacao.mission_class,
        ",".join(neuronios_efetivos),
        ",".join(classificacao.required_neurons),
        classificacao.confidence,
        classificacao.score,
        ",".join(classificacao.reason_codes),
    )
    _log_atividade(
        f"Classificação: {classificacao.mission_class} | "
        f"NAs efetivos: {', '.join(neuronios_efetivos)} | "
        f"Confiança: {classificacao.confidence:.1%}"
    )
    if deterministic_fast_mode:
        logger.info("[Flynn] Roteamento determinístico efetivo (fast-mode): na7,na2,na1")

    try:
        resultado = await cpf_instance.executar(
            req.descricao,
            api_id=mid,
            pipeline="cpf-completo",
            required_neurons=classificacao.required_neurons,
            mission_class=classificacao.mission_class,
            deterministic_fast_mode=deterministic_fast_mode,
        )
        _estado_atual["na_ativos"] = _ordenar_na_ativos(resultado.get("na_ativos", []))
        _estado_atual["em_execucao"] = False
        _estado_atual["ultimo_ciclo"] = datetime.now().isoformat()
        criar_programa_detectado = _deve_criar_programa(req.descricao, resultado.get("resposta", ""))
        criar_agente_detectado = _deve_criar_agente(req.descricao, resultado.get("resposta", "")) and not criar_programa_detectado

        intencao_criacao = await _detectar_intencao_criacao(req.descricao, resultado.get("resposta", ""))
        if intencao_criacao.target_type == "programa":
            criar_programa_detectado = True
            criar_agente_detectado = False
        elif intencao_criacao.target_type == "pessoa":
            criar_programa_detectado = False
            criar_agente_detectado = True

        criar_programa_detectado_heuristica = _deve_criar_programa(req.descricao, resultado.get("resposta", ""))
        criar_agente_detectado_heuristica = _deve_criar_agente(req.descricao, resultado.get("resposta", "")) and not criar_programa_detectado_heuristica
        logger.info(
            "[Flynn] Classificacao criacao: tipo=%s fonte=%s conf=%.2f motivo=%s | heuristica(programa=%s,pessoa=%s)",
            intencao_criacao.target_type,
            intencao_criacao.source,
            intencao_criacao.confidence,
            intencao_criacao.reason,
            criar_programa_detectado_heuristica,
            criar_agente_detectado_heuristica,
        )

        if (
            classificacao.mission_class == "deterministica"
            and not req.tipo_acao
            and criar_programa_detectado
        ):
            plano = ActionPlan(
                tipo="delegar",
                destino="dem",
                motivo="missão determinística com intenção de criação de programa",
            )
        elif (
            classificacao.mission_class == "deterministica"
            and not req.tipo_acao
            and criar_agente_detectado
        ):
            plano = ActionPlan(
                tipo="delegar",
                destino="arquiteto",
                motivo="missão determinística com intenção de criação de agente",
            )
        elif classificacao.mission_class == "deterministica" and not req.tipo_acao:
            plano = ActionPlan(
                tipo="nenhuma",
                motivo="missão determinística sem ação explícita; execução operacional ignorada",
            )
        else:
            plano = planear(
                req.descricao,
                resultado.get("resposta", ""),
                humana=False,
                tipo_acao=req.tipo_acao,
                destino=req.destino,
                comando=req.comando,
                script_nome=req.script_nome,
                script_conteudo=req.script_conteudo,
            )

        if (
            plano.tipo == "delegar"
            and not req.destino
            and criar_programa_detectado
            and plano.destino == "arquiteto"
        ):
            plano = ActionPlan(
                tipo="delegar",
                destino="dem",
                motivo="intenção de programa detectada com precedência sobre rota de agente",
            )

        acao_executada = None
        # Bloco 7: modo autonomo_full força auto_executar
        auto_executar_efetivo = req.auto_executar
        if req.modo_operacional == "autonomo_full":
            auto_executar_efetivo = True
            logger.info("[Flynn] 🤖 Modo autonomo_full ativo para missão [%s]", mid)

        if auto_executar_efetivo is not False:
            if plano.tipo == "delegar" and plano.destino:
                if (
                    plano.destino == "arquiteto"
                    and criar_agente_detectado
                    and not criar_programa_detectado
                ):
                    try:
                        checklist = await _executar_checklist_cli(
                            modo="criacao",
                            tipo="pessoa",
                            timeout=5.0,
                        )
                        checklist_payload = checklist.get("payload") if isinstance(checklist, dict) else None
                        if not checklist.get("ok") or not isinstance(checklist_payload, dict) or not checklist_payload.get("ready_for_creation", False):
                            acao_executada = {
                                "status": "bloqueado_preflight",
                                "destino": "arquiteto",
                                "motivo": "Checklist de criação falhou",
                                "checklist": checklist,
                            }
                            _log_atividade(f"Missão [{mid}] bloqueada por preflight de criação (pessoa).")
                        else:
                            # Bloco 2: payload canônico; Bloco 4: guardrails; Bloco 3+6: pipeline completo
                            agentes_conhecidos = None
                            try:
                                agentes_conhecidos = await _get_zelador_agentes_cached()
                            except Exception:
                                pass
                            creation_pl = _montar_payload_por_tipo("pessoa", req.descricao, resultado.get("resposta", ""), agentes_conhecidos)
                            gr_ok, gr_motivo, gr_cache = _validar_guardrails_criacao(
                                creation_pl.nome, creation_pl.proposito, mid, agentes_conhecidos
                            )
                            if gr_cache is not None:
                                acao_executada = {"status": "idempotente", "resultado_anterior": gr_cache}
                                _log_atividade(f"Missão [{mid}] retornou resultado idempotente (pessoa).")
                            elif not gr_ok:
                                acao_executada = {"status": "bloqueado_guardrail", "motivo": gr_motivo}
                                _log_atividade(f"Missão [{mid}] bloqueada por guardrail (pessoa): {gr_motivo}")
                            else:
                                child_task_id, parent_task_id, root_task_id = _child_task_ids(task_context, "arquiteto")
                                tc_criacao = {"child_task_id": child_task_id, "parent_task_id": parent_task_id, "root_task_id": root_task_id}
                                acao_executada = await _executar_criacao_completa(creation_pl, mid, tc_criacao)
                                if isinstance(acao_executada, dict):
                                    acao_executada["preflight"] = checklist_payload
                                    acao_executada["modo_operacional"] = req.modo_operacional
                    except Exception as exc:
                        logger.warning("[Flynn] Criação autônoma (pessoa) falhou: %s", exc)
                        acao_executada = {"status": "falha_criacao", "destino": "arquiteto", "erro": str(exc)}
                elif plano.destino == "dem" and criar_programa_detectado:
                    try:
                        checklist = await _executar_checklist_cli(
                            modo="criacao",
                            tipo="programa",
                            timeout=8.0,
                        )
                        checklist_payload = checklist.get("payload") if isinstance(checklist, dict) else None
                        if not checklist.get("ok") or not isinstance(checklist_payload, dict) or not checklist_payload.get("ready_for_creation", False):
                            acao_executada = {
                                "status": "bloqueado_preflight",
                                "destino": "dem",
                                "motivo": "Checklist de criação falhou",
                                "checklist": checklist,
                            }
                            _log_atividade(f"Missão [{mid}] bloqueada por preflight de criação (programa).")
                        else:
                            agentes_conhecidos = None
                            try:
                                agentes_conhecidos = await _get_zelador_agentes_cached()
                            except Exception:
                                pass
                            creation_pl = _montar_payload_por_tipo("programa", req.descricao, resultado.get("resposta", ""), agentes_conhecidos)
                            gr_ok, gr_motivo, gr_cache = _validar_guardrails_criacao(
                                creation_pl.nome, creation_pl.proposito, mid, agentes_conhecidos
                            )
                            if gr_cache is not None:
                                acao_executada = {"status": "idempotente", "resultado_anterior": gr_cache}
                                _log_atividade(f"Missão [{mid}] retornou resultado idempotente (programa).")
                            elif not gr_ok:
                                acao_executada = {"status": "bloqueado_guardrail", "motivo": gr_motivo}
                                _log_atividade(f"Missão [{mid}] bloqueada por guardrail (programa): {gr_motivo}")
                            else:
                                child_task_id, parent_task_id, root_task_id = _child_task_ids(task_context, "dem")
                                tc_criacao = {"child_task_id": child_task_id, "parent_task_id": parent_task_id, "root_task_id": root_task_id}
                                acao_executada = await _executar_criacao_completa(creation_pl, mid, tc_criacao)
                                if isinstance(acao_executada, dict):
                                    acao_executada["preflight"] = checklist_payload
                                    acao_executada["modo_operacional"] = req.modo_operacional
                    except Exception as exc:
                        logger.warning("[Flynn] Criação autônoma (programa) falhou: %s", exc)
                        acao_executada = {
                            "status": "falha_delegacao",
                            "destino": "dem",
                            "erro": str(exc),
                        }
                else:
                    delegadores = {
                        "arquiteto": delegar_para_arquiteto,
                        "zelador": delegar_para_zelador,
                        "oraculo": delegar_para_oraculo,
                        "dem": delegar_para_dem,
                    }
                    handler = delegadores.get(plano.destino)
                    if handler is not None:
                        try:
                            child_task_id, parent_task_id, root_task_id = _child_task_ids(task_context, plano.destino)
                            acao_executada = await delegar_missao_com_task(
                                destino=plano.destino,
                                descricao=req.descricao,
                                contexto=resultado.get("resposta", ""),
                                task_id=child_task_id,
                                parent_task_id=parent_task_id,
                                root_task_id=root_task_id,
                                requested_by="flynn",
                                owned_by=plano.destino,
                            )
                        except Exception as exc:
                            logger.warning(
                                "[Flynn] Delegação para %s falhou: %s",
                                plano.destino,
                                exc,
                            )
                            acao_executada = {
                                "status": "falha_delegacao",
                                "destino": plano.destino,
                                "erro": str(exc),
                            }
            elif plano.tipo == "criar_script" and plano.script_nome and plano.script_conteudo:
                acao_executada = {
                    "status": "criado",
                    "path": await na8_consciencia.criar_script(plano.script_nome, plano.script_conteudo),
                }
            elif plano.tipo == "executar_host" and plano.comando and exec_enabled():
                acao_executada = executar_comando(plano.comando, timeout_seconds=30).as_dict()

        if acao_executada is None:
            acao_executada = {
                "status": "nao_executada",
                "motivo": plano.motivo or "nenhuma ação operacional aplicável",
            }

        if (
            classificacao.mission_class == "deterministica"
            and deterministic_fast_mode
            and _missao_observabilidade(req.descricao.lower())
            and acao_executada.get("status") == "nao_executada"
        ):
            acao_executada = await _executar_checagem_observabilidade_sync()

        tempo_total_ms = int((time.perf_counter() - missao_start_perf) * 1000)
        na_ativos_ordenados = _ordenar_na_ativos(resultado.get("na_ativos", []))
        _log_atividade(f"Missão [{mid}] concluída. NAs: {na_ativos_ordenados}. Tokens: {resultado.get('tokens_cpf',0)}")
        # Captura outputs individuais dos NAs do bus para o modal de detalhes
        from na_bus import get_na_log
        na_outs = {n: get_na_log(n) for n in ["na1","na2","na3","na4","na5","na6","na7","na8"]}
        _registrar_missao(
            mid, req.descricao, "completed",
            obs=f"NAs: {','.join(na_ativos_ordenados)}",
            resposta=resultado.get("resposta", ""),
            na_ativos=na_ativos_ordenados,
            na_outputs=na_outs,
            tokens=resultado.get("tokens_cpf", 0),
            tempo_total_ms=tempo_total_ms,
            classificacao={
                "mission_class": classificacao.mission_class,
                "llm_required": classificacao.llm_required,
                "confidence": classificacao.confidence,
            },
            execucao=acao_executada,
        )
        token_usage = _token_usage_info(resultado)
        token_meta = _token_info(resultado.get("tokens_cpf", 0))
        logger.info(
            "[Flynn] ✅ Missão [%s] concluída. Tempo: %sms. Tokens: %s (prompt=%s completion=%s origem=%s)",
            mid,
            tempo_total_ms,
            resultado.get("tokens_cpf", 0),
            token_usage.get("prompt_tokens", 0),
            token_usage.get("completion_tokens", 0),
            token_meta.get("origem", "desconhecida"),
        )
        _log_atividade(f"Missão [{mid}] tempo total: {tempo_total_ms}ms")
        _salvar_missoes()
        _registrar_ultima_execucao(
            {
                "status": "sucesso",
                "missao_id": mid,
                "resposta": resultado.get("resposta", ""),
                "na_ativos": na_ativos_ordenados,
                "proxima_fase": resultado.get("proxima_fase", ""),
                "infra_status": resultado.get("infra_status", ""),
                "tokens": resultado.get("tokens_cpf", 0),
                "tempo_total_ms": tempo_total_ms,
                "tokens_info": _token_info(resultado.get("tokens_cpf", 0)),
                "tokens_breakdown": _token_usage_info(resultado),
                "classificacao": {
                    "mission_class": classificacao.mission_class,
                    "llm_required": classificacao.llm_required,
                    "required_neurons": classificacao.required_neurons,
                    "effective_neurons": neuronios_efetivos,
                    "confidence": classificacao.confidence,
                    "score": classificacao.score,
                    "reason_codes": classificacao.reason_codes,
                },
                "acao_planejada": plano.as_dict(),
                "acao_executada": acao_executada,
                "execucao": acao_executada,
                "intencao_criacao": {
                    "target_type": intencao_criacao.target_type,
                    "confidence": intencao_criacao.confidence,
                    "source": intencao_criacao.source,
                    "reason": intencao_criacao.reason,
                },
                "task_context": task_context,
            }
        )
        task_record = build_task_record(
            task_context=task_context,
            title=f"Missão Flynn {mid}",
            description=req.descricao,
            status="completed",
            priority="media",
            current_role="leader",
            acceptance_criteria=["resposta da missão registrada"],
            evidence=[{"type": "log", "reference": f"missao:{mid}"}],
            summary="Missão concluída",
            status_note="completed",
            next_action="aguardar próxima missão",
        )
        _registrar_tarefa(task_record)
        await _atualizar_disc_work(task_context, "completed")
        
        # Marcar missão como concluída e processar próxima da fila
        async with _lock_missao:
            _missao_em_execucao = None
            if _fila_missoes:
                proxima = _fila_missoes.pop(0)
                logger.info(
                    f"[Flynn] ▶️ Próxima missão da fila liberada: [{proxima['id']}] "
                    f"({len(_fila_missoes)} ainda aguardando). Cliente deve reenqueuear."
                )
                _log_atividade(f"Próxima missão na fila: [{proxima['id']}]")

            logger.info(
                "[API-Flynn] [DONE] api_id=%s task_id=%s parent_task_id=%s pipeline=%s tempo_ms=%s tokens=%s nas=%s cpf_id=%s",
                mid,
                task_context.get("task_id", "-"),
                task_context.get("parent_task_id", "-"),
                "cpf-completo",
                tempo_total_ms,
                resultado.get("tokens_cpf", 0),
                ",".join(na_ativos_ordenados) if na_ativos_ordenados else "nenhum",
                resultado.get("cpf_id", "n/a"),
            )
            logger.info("=============================================================")
            logger.info("🏁 FIM DA MISSAO")
            logger.info("=============================================================")
            logger.info("[API-Flynn] [TRACE] api_id=%s", mid)
        
        return JSONResponse({
            "status": "sucesso",
            "missao_id": mid,
            "resposta": resultado.get("resposta", ""),
            "na_ativos": na_ativos_ordenados,
            "proxima_fase": resultado.get("proxima_fase", ""),
            "infra_status": resultado.get("infra_status", ""),
            "tokens": resultado.get("tokens_cpf", 0),
            "tempo_total_ms": tempo_total_ms,
            "tokens_info": _token_info(resultado.get("tokens_cpf", 0)),
            "tokens_breakdown": _token_usage_info(resultado),
            "classificacao": {
                "mission_class": classificacao.mission_class,
                "llm_required": classificacao.llm_required,
                "required_neurons": classificacao.required_neurons,
                "effective_neurons": neuronios_efetivos,
                "confidence": classificacao.confidence,
                "score": classificacao.score,
                "reason_codes": classificacao.reason_codes,
            },
            "acao_planejada": plano.as_dict(),
            "acao_executada": acao_executada,
            "execucao": acao_executada,
            "intencao_criacao": {
                "target_type": intencao_criacao.target_type,
                "confidence": intencao_criacao.confidence,
                "source": intencao_criacao.source,
                "reason": intencao_criacao.reason,
            },
            "task_context": task_context,
        })
    except Exception as e:
        async with _lock_missao:
            _missao_em_execucao = None
        _estado_atual["em_execucao"] = False
        _registrar_missao(mid, req.descricao, "error", str(e))
        _salvar_missoes()
        _registrar_ultima_execucao(
            {
                "status": "erro",
                "missao_id": mid,
                "erro": str(e),
                "descricao": req.descricao,
                "task_context": task_context,
            }
        )
        task_record = build_task_record(
            task_context=task_context,
            title=f"Missão Flynn {mid}",
            description=req.descricao,
            status="blocked",
            priority="media",
            current_role="leader",
            acceptance_criteria=["erro registrado e reportado"],
            evidence=[{"type": "log", "reference": f"missao:{mid}"}],
            summary="Missão bloqueada por erro",
            status_note="blocked",
            blocker_reason=str(e),
            next_action="reanalisar classificação e ação planejada",
        )
        _registrar_tarefa(task_record)
        await _atualizar_disc_work(task_context, "blocked", blockers=[str(e)])
        logger.error(f"[Flynn] ❌ Erro na missão [{mid}]: {e}", exc_info=True)
        logger.info(
            "[API-Flynn] [DONE] api_id=%s task_id=%s parent_task_id=%s pipeline=%s tempo_ms=%s status=erro",
            mid,
            task_context.get("task_id", "-"),
            task_context.get("parent_task_id", "-"),
            "cpf-completo",
            0,
        )
        logger.info("=============================================================")
        logger.info("🏁 FIM DA MISSAO")
        logger.info("=============================================================")
        logger.info("[API-Flynn] [TRACE] api_id=%s", mid)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/ciclo-consciencia")
async def ciclo_consciencia():
    logger.info("[Flynn] 🔄 Ciclo de consciência disparado manualmente.")
    _log_atividade("Ciclo manual disparado.")
    prompt = (
        "Execute seu ciclo de consciência autônomo. "
        "Avalie o estado do Nexus e identifique ações críticas. "
        "Seja cirúrgico."
    )
    try:
        resultado = await cpf_instance.executar(prompt)
        _log_atividade(
            "Ciclo concluído: "
            f"estado={resultado.get('erro') and 'erro' or 'ok'} | "
            f"acao={resultado.get('acao_planejada', {}).get('tipo', 'nenhuma') if isinstance(resultado, dict) else 'desconhecida'}"
        )
        return JSONResponse({
            "status": "ciclo_concluido",
            "decisoes": resultado.get("resposta", ""),
            "na_ativos": _ordenar_na_ativos(resultado.get("na_ativos", [])),
            "proxima_fase": resultado.get("proxima_fase", ""),
            "infra_status": resultado.get("infra_status", ""),
            "timestamp": datetime.now().isoformat(),
        })
    except Exception as e:
        logger.error(f"[Flynn] ❌ Erro no ciclo: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/atividade/estado")
async def estado_atual():
    """Retorna o estado em tempo real de Flynn — usado pelo painel."""
    from na_bus import get_running
    return JSONResponse({
        **_estado_atual,
        "na_ativos": _ordenar_na_ativos(_estado_atual.get("na_ativos", [])),
        "na_correndo": get_running(),
        "checkpoint_disponivel": ckpt.existe(),
        "checkpoint_missao": (ckpt.carregar() or {}).get("missao", "") if ckpt.existe() else "",
    })


@app.post("/atividade/pausar")
async def pausar_atividade():
    """Pausa o ciclo autônomo e salva o estado atual como checkpoint."""
    global _pausar_ciclo
    _pausar_ciclo = True
    cfg = _ler_config()
    cfg["enabled"] = False
    _salvar_config(cfg)

    missao = _estado_atual.get("missao_atual", "Nenhuma missão ativa.")
    progresso = f"Flynn pausado em {datetime.now().strftime('%H:%M')}. " \
                f"NAs ativos: {_estado_atual.get('na_ativos',[])}. " \
                f"Próxima fase: {_estado_atual.get('proxima_fase','')}"
    cp = ckpt.salvar(
        missao=missao,
        estado={"proxima_fase": _estado_atual.get("proxima_fase", "")},
        progresso=progresso,
        na_ativos=_ordenar_na_ativos(_estado_atual.get("na_ativos", [])),
    )
    _log_atividade(f"⏸ Atividade pausada por Delphus. Checkpoint salvo.")
    logger.info(f"[Flynn] ⏸ Pausado por Delphus. Checkpoint: '{missao}'")
    return JSONResponse({
        "status": "pausado",
        "missao": missao,
        "progresso": progresso,
        "checkpoint_salvo": True,
        "timestamp": cp["timestamp"],
    })


@app.post("/atividade/retomar")
async def retomar_atividade():
    """Retoma a atividade do último checkpoint."""
    global _pausar_ciclo, _ciclo_task
    if not ckpt.existe():
        raise HTTPException(status_code=404, detail="Nenhum checkpoint disponível.")

    cp = ckpt.carregar()
    _pausar_ciclo = False
    cfg = _ler_config()
    cfg["enabled"] = True
    _salvar_config(cfg)

    missao_original = cp.get("missao", "")
    instrucao = cp.get("instrucao_retomada", missao_original)
    _log_atividade(f"▶ Retomando de checkpoint: '{missao_original}'")
    logger.info(f"[Flynn] ▶ Retomando checkpoint: '{missao_original}'")

    # Reiniciar o loop de consciência
    if _ciclo_task:
        _ciclo_task.cancel()
    _ciclo_task = asyncio.create_task(_loop_consciencia())

    ckpt.limpar()
    return JSONResponse({
        "status": "retomado",
        "missao": missao_original,
        "instrucao_retomada": instrucao,
        "checkpoint_timestamp": cp.get("timestamp"),
    })


@app.get("/log")
async def ver_log():
    """Retorna log de atividade recente de Flynn."""
    return JSONResponse({
        "atividade_recente": _estado_atual.get("atividade_recente", []),
        "missoes": _estado_atual.get("missoes", []),
        "timestamp": datetime.now().isoformat(),
    })


@app.post("/missoes/limpar")
async def limpar_missoes():
    """Limpa o histórico de missões usado pela tabela do painel."""
    _estado_atual["missoes"] = []
    _salvar_missoes()
    _log_atividade("Histórico de missões limpo por Delphus.")
    return JSONResponse({
        "status": "ok",
        "message": "Histórico de missões limpo.",
        "timestamp": datetime.now().isoformat(),
    })


@app.post("/fila/limpar")
async def limpar_fila(somente_criacao: bool = True):
    """Limpa a fila de missões pendentes, com opção de focar apenas criação de agentes."""

    global _fila_missoes
    lock = _lock_missao or asyncio.Lock()

    async with lock:
        antes = len(_fila_missoes)
        if somente_criacao:
            pendentes = [item for item in _fila_missoes if not _fila_item_eh_criacao_agente(item)]
            removidas = antes - len(pendentes)
            _fila_missoes = pendentes
        else:
            removidas = antes
            _fila_missoes = []

    escopo = "criacao_agente" if somente_criacao else "todas"
    _log_atividade(f"Fila limpa por Delphus: removidas={removidas}, escopo={escopo}.")

    return JSONResponse(
        {
            "status": "ok",
            "escopo": escopo,
            "removidas": removidas,
            "fila_restante": len(_fila_missoes),
            "missao_em_execucao": _missao_em_execucao,
            "timestamp": datetime.now().isoformat(),
        }
    )


@app.get("/neuronios/feed")
async def neuronios_feed():
    """Feed em tempo real da atividade dos neurônios — lido pelo painel."""
    from na_bus import get_feed, get_na_log, get_running
    return JSONResponse({
        "feed": get_feed(50),
        "running": get_running(),
        "por_neuronio": {
            n: get_na_log(n) for n in ["na1","na2","na3","na4","na5","na6","na7","na8"]
        },
    })


@app.get("/ciclo/config")
async def get_ciclo():
    cfg = _ler_config()
    interval = cfg.get("interval_seconds", _DEFAULT_INTERVAL)
    return JSONResponse({
        "interval_seconds": interval,
        "interval_minutes": interval // 60,
        "enabled": cfg.get("enabled", True),
    })


@app.put("/ciclo/config")
async def set_ciclo(req: CicloConfig):
    global _ciclo_task
    cfg = _ler_config()
    if req.interval_minutes is not None:
        cfg["interval_seconds"] = req.interval_minutes * 60
    elif req.interval_seconds is not None:
        cfg["interval_seconds"] = req.interval_seconds
    if req.enabled is not None:
        cfg["enabled"] = req.enabled
    _salvar_config(cfg)

    if _ciclo_task:
        _ciclo_task.cancel()
    _ciclo_task = asyncio.create_task(_loop_consciencia())

    interval = cfg["interval_seconds"]
    logger.info(f"[Flynn] ⚙ Ciclo reconfigurado: {interval}s ({interval//60}min), enabled={cfg.get('enabled')}")
    _log_atividade(f"Ciclo reconfigurado para {interval//60}min.")
    return JSONResponse({
        "status": "reconfigurado",
        "interval_seconds": interval,
        "interval_minutes": interval // 60,
        "enabled": cfg.get("enabled", True),
    })


@app.post("/criar-script")
async def criar_script(req: ScriptRequest):
    if not req.nome or not req.conteudo:
        raise HTTPException(status_code=400, detail="Nome e conteudo obrigatorios.")
    path = await na8_consciencia.criar_script(req.nome, req.conteudo)
    logger.info(f"[Flynn] 📝 Script criado: {path}")
    return JSONResponse({"status": "criado", "path": path})


@app.post("/delegar")
async def delegar(req: DelegacaoRequest):
    """Encaminha uma missão textual para outro agente da civilização."""
    destino = req.destino.strip().lower()
    descricao = req.descricao.strip()
    contexto = req.contexto.strip()

    if not descricao:
        raise HTTPException(status_code=400, detail="Descrição obrigatória.")

    mapa = {
        "arquiteto": delegar_para_arquiteto,
        "zelador": delegar_para_zelador,
        "oraculo": delegar_para_oraculo,
        "dem": delegar_para_dem,
    }
    handler = mapa.get(destino)
    if handler is None:
        raise HTTPException(status_code=400, detail=f"Destino inválido: {req.destino}")

    resultado = await handler(descricao, contexto)
    _log_atividade(f"Missão delegada para {destino}: {descricao}")
    return JSONResponse({"status": "delegada", **resultado})


@app.post("/executar-host")
async def executar_host(req: HostExecRequest):
    """Executa um comando no host/processo do Flynn, se habilitado por env."""
    if not exec_enabled():
        raise HTTPException(status_code=403, detail="Execução de comandos desabilitada.")

    try:
        resultado = executar_comando(
            req.comando,
            cwd=req.cwd,
            timeout_seconds=req.timeout_seconds or 30,
        )
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    _log_atividade(f"Comando host executado: {resultado.comando}")
    return JSONResponse({"status": "executado", **resultado.as_dict()})


@app.get("/disc")
async def ver_disco():
    disc_path = Path(__file__).parent / "disc.yaml"
    if not disc_path.exists():
        raise HTTPException(status_code=404, detail="Disco nao encontrado.")
    with open(disc_path, encoding="utf-8") as f:
        return JSONResponse(yaml.safe_load(f))


@app.get("/ultima-execucao")
async def ultima_execucao():
    """Returns the latest mission execution snapshot for quick audit."""

    if not _ultima_execucao:
        raise HTTPException(status_code=404, detail="Nenhuma execução registrada.")
    payload = {**_ultima_execucao, "task_metrics": _task_metrics()}
    return JSONResponse(payload)


@app.get("/tarefas")
async def listar_tarefas(limit: int = 20):
    """Lista tarefas recentes para auditoria operacional."""
    limit = max(1, min(limit, 200))
    tarefas = list(_tarefas_estado.values())
    tarefas.sort(key=lambda item: item.get("updated_at", ""), reverse=True)
    return JSONResponse({
        "total": len(tarefas),
        "task_metrics": _task_metrics(),
        "items": tarefas[:limit],
    })


@app.get("/tarefas/{task_id}")
async def obter_tarefa(task_id: str):
    """Retorna a tarefa correlacionada por task_id para auditoria direta."""
    task = _tarefas_estado.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail=f"Tarefa {task_id} não encontrada.")
    return JSONResponse(task)


@app.put("/disc/fases-concluidas")
async def marcar_fases(req: FasesConcluidas):
    for fase in req.fases:
        await na8_consciencia.atualizar_fase_concluida(fase)
    disc_path = Path(__file__).parent / "disc.yaml"
    with open(disc_path, encoding="utf-8") as f:
        disc = yaml.safe_load(f)
    pendentes = disc.get("missao_primaria", {}).get("fases_pendentes", [])
    logger.info(f"[Flynn] 📌 Fases marcadas como concluídas: {req.fases}")
    return JSONResponse({"status": "atualizado", "fases_pendentes_restantes": pendentes})


@app.get("/roadmap")
async def ver_roadmap():
    """Retorna roadmap normalizado com array unificado de fases (status + plano por fase)."""
    disc_path = Path(__file__).parent / "disc.yaml"
    if not disc_path.exists():
        raise HTTPException(status_code=404, detail="Disco nao encontrado.")
    with open(disc_path, encoding="utf-8") as f:
        disc = yaml.safe_load(f)
    missao = disc.get("missao_primaria", {})

    # Planos de implementação por fase
    _planos = {
        "Fase 3": ["Configurar coleção Qdrant 'egregor'", "Implementar API de escrita coletiva", "Conectar agentes ao Egregor via NA5", "Testar memória compartilhada entre agentes"],
        "Fase 4": ["Validar health do Zelador (:9002)", "Ativar Contador para ciclos financeiros", "Testar delegação Flynn→Zelador→Container", "Configurar alertas automáticos"],
        "Fase 5": ["Bootstrap automático ao iniciar Docker", "Conectar todos os Fundadores ao Egregor", "Oráculo validando trajetórias em ciclos", "DEM orquestrando fluxo entre Fundadores"],
        "Fase 6": ["Flynn envia spec ao Arquiteto via /missao", "Arquiteto gera DNA + código + Dockerfile", "Zelador constrói imagem via Docker socket", "Novo agente integrado ao Egregor automaticamente"],
        "Fase 7": ["Árbitro julga disputas entre CPFs", "LLM A vs LLM B — vence quem gera mais legado", "DNA vencedor herda ciclos do perdedor", "Evolução registrada no Obsidian"],
        "Fase 8": ["Criar estrutura de Vila (grupo de 4-8 agentes)", "Cada vila tem Egregora própria", "Vilas competem por missões do Delphus", "Vilas de Negócio geram receita autônoma"],
    }

    def _get_plano(fase_str: str) -> list:
        for key, plano in _planos.items():
            if key in fase_str:
                return plano
        return []

    fases = []
    for f in missao.get("fases_concluidas", []):
        fases.append({"descricao": f, "status": "concluida", "plano": []})

    # Verificar quais fases pendentes têm agentes ativos
    agentes_ativos = set()
    try:
        agentes_payload = await _get_zelador_agentes_cached()
        agentes_ativos = _agentes_ativos_from_payload(agentes_payload)
    except Exception:
        pass

    for i, f in enumerate(missao.get("fases_pendentes", [])):
        # Fase ativa se é a próxima E não requer agente que ainda não está rodando
        if i == 0:
            status = "ativa"
        else:
            # Marca como ativa se o agente da fase já está rodando
            f_lower = f.lower()
            if "zelador" in f_lower and "zelador" in agentes_ativos:
                status = "ativa"
            else:
                status = "pendente"
        fases.append({"descricao": f, "status": status, "plano": _get_plano(f)})

    # Legado score
    legado_score = 0.0
    try:
        for m in _estado_atual.get("missoes", []):
            legado_score = round(legado_score + 0.01, 3)
    except Exception:
        pass

    return JSONResponse({
        "fases": fases,
        "proxima": missao.get("fases_pendentes", ["Nenhuma"])[0],
        "legado_score": round(min(legado_score, 1.0), 3),
        "agentes_totais": len(agentes_ativos) if agentes_ativos else None,
        "timestamp": datetime.now().isoformat(),
    })


@app.get("/missao/{missao_id}")
async def get_missao_detalhe(missao_id: str):
    """Retorna detalhes completos de uma missão para o modal do painel."""
    for m in _estado_atual.get("missoes", []):
        if m.get("id") == missao_id:
            return JSONResponse(m)
    raise HTTPException(status_code=404, detail=f"Missão {missao_id} não encontrada.")


if __name__ == "__main__":
    access_log_enabled = os.getenv("NEXUS_UVICORN_ACCESS_LOG", "false").strip().lower() in {"1", "true", "yes", "on"}
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("FLYNN_PORT", "8090")), access_log=access_log_enabled)
