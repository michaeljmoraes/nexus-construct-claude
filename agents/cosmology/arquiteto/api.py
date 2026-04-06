"""
API REST do Arquiteto — FastAPI na porta 8100.
Fundador 2: cria agentes, gera DNA + 7 NeuroAgentes + API. O construtor da civilização.
"""
import asyncio
import json
import logging
import os
import re
import sys
import time
import unicodedata
import uuid
from contextlib import asynccontextmanager
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Literal, Optional

import httpx
import yaml
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from qdrant_client import QdrantClient
from langfuse import Langfuse
from shared.nexus_workflows import (
    list_workflows,
    match_workflows,
    workflow_catalog_summary,
    workflow_match_to_dict,
    workflow_to_dict,
)
from shared.disc import apply_task_to_disc, build_task_context, build_task_record

# Adjust sys.path to find shared module
project_root = Path(__file__).parent.parent.parent.parent
load_dotenv(project_root / ".env")
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(Path(__file__).parent))

from cpf import CPF
from neuro import na5_memoria
from host_exec import exec_enabled as host_exec_enabled, executar_comando as executar_comando_host

logger = logging.getLogger("arquiteto.api")
logger.setLevel(os.getenv("NEXUS_LOG_LEVEL", "INFO"))
if not logger.handlers:
    _handler = logging.StreamHandler()
    _handler.setFormatter(logging.Formatter("%(asctime)s [%(name)s] %(levelname)s: %(message)s"))
    logger.addHandler(_handler)
logger.propagate = False

_BOOT_ID = uuid.uuid4().hex[:8]


def _boot_tag() -> str:
    return f"boot={_BOOT_ID}"

dna: dict = {}
cpf_instance: CPF = None
qdrant_client: QdrantClient = None
disc_proposito: dict = {}
_missao_seq: int = 0
_missoes_async: dict[str, dict] = {}
_tarefas_estado: dict[str, dict[str, Any]] = {}
_ultima_execucao: dict[str, Any] = {}

_DISC_PROPOSITO_PATH = Path(__file__).parent / "disc.yaml"
_TAREFAS_PATH = Path(__file__).parent / "tarefas_log.json"
_EXECUTOR_BASE_NEURONS = ["na7", "na2", "na6", "na1"]
_CONTINUITY_NEURONS = ["na5", "na9"]
_COGNITIVE_NEURONS = ["na3", "na4"]
_COGNITIVE_CONFIDENCE_THRESHOLD = float(os.getenv("ARQUITETO_COGNITIVE_CONFIDENCE_THRESHOLD", "0.75"))
FORCE_COGNITIVE_MODE = os.getenv("NEXUS_FORCE_COGNITIVE_MISSIONS", "true").strip().lower() in {"1", "true", "yes", "on"}


@dataclass(slots=True)
class MissionClassification:
    """Resumo da intenção identificada antes da criação/missão."""

    mission_class: Literal["construcao", "validacao", "delegacao", "observabilidade", "ambigua"]
    workflow_class: str
    confidence: float
    score: int
    required_neurons: list[str]
    effective_neurons: list[str]
    fast_path: bool
    reason_codes: list[str]
    workflow_candidates: list[dict]


@dataclass(slots=True)
class RoutingDecision:
    """Decisão final de roteamento híbrido para o Arquiteto."""

    execution_mode: Literal["deterministico", "cognitivo"]
    deterministic_fast_mode: bool
    required_neurons: list[str]
    effective_neurons: list[str]
    trigger_reasons: list[str]


class DiscoPropositoRequest(BaseModel):
    """Atualização mínima do disco de propósito do Arquiteto."""

    current_focus: str
    initiative: str = ""
    contexto: str = ""


def _next_missao_id() -> str:
    """Return a sequential mission id for runtime logs."""

    global _missao_seq
    _missao_seq += 1
    return f"MA-{_missao_seq:03d}"


def _carregar_tarefas() -> dict[str, dict[str, Any]]:
    if not _TAREFAS_PATH.exists():
        return {}
    try:
        data = json.loads(_TAREFAS_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _salvar_tarefas() -> None:
    try:
        _TAREFAS_PATH.write_text(json.dumps(_tarefas_estado, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception as exc:
        logger.warning("[Arquiteto] Falha ao persistir tarefas: %s", exc)


def _registrar_tarefa(task: dict[str, Any]) -> None:
    _tarefas_estado[task["task_id"]] = task
    _salvar_tarefas()


def _registrar_ultima_execucao(payload: dict[str, Any]) -> None:
    global _ultima_execucao
    _ultima_execucao = payload


async def _atualizar_disc_work(task_context: dict[str, Any], status: str, blockers: list[str] | None = None) -> None:
    global disc_proposito
    atualizado = apply_task_to_disc(
        disc_proposito,
        task_context=task_context,
        role="executor",
        status=status,
        blockers=blockers,
        next_checkpoint="mission_update",
        default_report_to="flynn",
        default_max_parallel_tasks=3,
        default_escalation_targets=["oraculo", "flynn"],
    )
    disc_proposito = atualizado
    await asyncio.to_thread(_salvar_disc_proposito, disc_proposito)


def _normalizar_texto(valor: str) -> str:
    base = unicodedata.normalize("NFKD", valor or "")
    sem_acento = "".join(ch for ch in base if not unicodedata.combining(ch))
    return sem_acento.strip().lower()


def _usa_ollama_direto() -> bool:
    return os.getenv("ARQUITETO_USE_OLLAMA_DIRECT", "true").strip().lower() in {"1", "true", "yes", "on"}


def _resolver_modelo_local(modelo_alias: str) -> str:
    """Mapeia aliases legados para nomes reais do Ollama quando o modo direto está ativo."""

    if not _usa_ollama_direto():
        return modelo_alias

    alias_map = {
        "mistral-local": "mistral:7b",
        "deepseek-coder-local": "deepseek-coder:6.7b",
        "qwen-local": "qwen2.5:7b",
        "phi3-local": "phi3:mini",
        "na-fast": os.getenv("ARQUITETO_FAST_MODEL", "qwen2.5:7b"),
        "arquiteto-primary": os.getenv("ARQUITETO_NA1_MODEL", "qwen2.5:7b"),
        "arquiteto-fallback": os.getenv("ARQUITETO_FALLBACK_MODEL", "deepseek-coder:6.7b"),
    }
    return alias_map.get(modelo_alias, modelo_alias)


def _token_info(tokens: int) -> dict:
    """Describe token origin and cost semantics for mission responses."""

    local_mode = _usa_ollama_direto()
    origem = "ollama_local" if local_mode else "litellm_gateway"
    return {
        "tokens_total": int(tokens or 0),
        "origem": origem,
        "custo_estimado_usd": 0.0 if local_mode else None,
        "observacao": "Contagem de tokens não implica custo financeiro no modo local.",
    }


def _token_usage_info(resultado: dict) -> dict:
    """Return prompt/completion breakdown for mission responses."""

    usage = resultado.get("token_usage", {}) if isinstance(resultado, dict) else {}
    if not isinstance(usage, dict):
        usage = {}
    return {
        "prompt_tokens": int(usage.get("prompt_tokens", 0) or 0),
        "completion_tokens": int(usage.get("completion_tokens", 0) or 0),
        "total_tokens": int(usage.get("total_tokens", 0) or 0),
    }


def _default_disc_proposito() -> dict:
    """Build the default purpose disc for the Arquiteto itself."""

    return {
        "schema_version": "1.0",
        "agent": {
            "name": "arquiteto",
            "class": "founder",
            "domain": "cosmology",
        },
        "identity": {
            "archetype": "construtor de agentes",
            "role": "materializar agentes com propósito e iniciativa",
            "operational_signature": "founder-architect:8100",
        },
        "purpose": {
            "base": "Gerar e instanciar agentes completos: DNA, 7 NeuroAgentes, API, Dockerfile.",
            "current_focus": "Gerar e instanciar agentes completos: DNA, 7 NeuroAgentes, API, Dockerfile.",
            "initiative": "Tomar a iniciativa de materializar agentes alinhados ao propósito validado pelo Oráculo.",
            "limits": [
                "no hidden side effects",
                "respect explicit API contract",
                "validate purpose before creation",
            ],
            "initiative_triggers": [
                "novo agente",
                "criar agente",
                "materializar agente",
                "validar propósito",
                "implantar agente",
            ],
        },
        "governance": {
            "official_operator": "delphus",
            "governed_by": "delphus",
            "active_policies": [
                "purpose-first",
                "initiative-within-limits",
                "vault-first",
            ],
        },
        "capabilities": {
            "accepted_inputs": ["http-json"],
            "expected_outputs": ["json"],
            "allowed_actions": ["health", "criar-agente", "missao", "workflows", "disco-proposito"],
            "forbidden_actions": [
                "banking",
                "financial transactions",
                "filesystem outside vault",
            ],
        },
        "continuity": {
            "state": "active",
            "recurrences": 0,
            "next_review": "startup",
        },
        "observability": {
            "last_cycle": None,
            "health": "unknown",
            "alerts": [],
        },
        "runtime": {
            "name": "arquiteto",
            "type": "founder",
            "port": 8100,
            "model": "mistral:7b",
            "restart": "unless-stopped",
        },
    }


def _disc_proposito_sanitizado(disc: dict | None) -> dict:
    base = _default_disc_proposito()
    if not isinstance(disc, dict):
        return base

    for key in ("agent", "identity", "purpose", "governance", "capabilities", "continuity", "observability", "runtime"):
        valor = disc.get(key)
        if isinstance(valor, dict):
            base[key].update(valor)

    base["schema_version"] = disc.get("schema_version", base["schema_version"])
    return base


def _ler_disc_proposito() -> dict:
    if not _DISC_PROPOSITO_PATH.exists():
        return _default_disc_proposito()
    try:
        loaded = yaml.safe_load(_DISC_PROPOSITO_PATH.read_text(encoding="utf-8")) or {}
        return _disc_proposito_sanitizado(loaded)
    except Exception as exc:
        logger.warning("[Arquiteto] Falha ao ler disco de propósito: %s", exc)
        fallback = _default_disc_proposito()
        try:
            _salvar_disc_proposito(fallback)
            logger.info("[Arquiteto] Disco de propósito regenerado automaticamente após falha de parse.")
        except Exception as save_exc:
            logger.warning("[Arquiteto] Falha ao regenerar disco de propósito: %s", save_exc)
        return fallback


def _salvar_disc_proposito(disc: dict) -> None:
    _DISC_PROPOSITO_PATH.write_text(yaml.safe_dump(disc, allow_unicode=True, sort_keys=False), encoding="utf-8")


async def _garantir_disc_proposito() -> dict:
    """Load or initialize the Arquiteto purpose disc on startup."""

    global disc_proposito
    disc = _disc_proposito_sanitizado(_ler_disc_proposito())
    if disc != disc_proposito:
        disc_proposito = disc
        await asyncio.to_thread(_salvar_disc_proposito, disc_proposito)
    return disc_proposito


async def _atualizar_disc_proposito(current_focus: str, initiative: str = "", contexto: str = "") -> dict:
    """Update the current focus/initiative in the Arquiteto purpose disc."""

    global disc_proposito
    disc = _disc_proposito_sanitizado(disc_proposito or _ler_disc_proposito())
    disc["purpose"]["current_focus"] = current_focus.strip() or disc["purpose"].get("base", current_focus)
    if initiative:
        disc["purpose"]["initiative"] = initiative.strip()
    if contexto:
        disc["observability"]["last_context"] = contexto.strip()
    disc["observability"]["last_cycle"] = datetime.now().isoformat()
    disc["observability"]["health"] = "active"
    disc_proposito = disc
    await asyncio.to_thread(_salvar_disc_proposito, disc)
    return disc


def _classificar_intencao(nome: str, proposito: str, contexto: str = "") -> MissionClassification:
    """Classifica o pedido do Arquiteto e retorna workflow candidates canônicos."""

    texto = _normalizar_texto(" ".join(part for part in (nome, proposito, contexto) if part))
    candidates = [] if FORCE_COGNITIVE_MODE else [workflow_match_to_dict(match) for match in match_workflows(texto, limit=5)]

    top_workflow = candidates[0]["workflow"] if candidates else {}
    top_slug = str(top_workflow.get("slug", ""))
    top_class = str(top_workflow.get("workflow_class", "")) if top_workflow else ""

    if top_slug in {"agent_birth_materialization", "protocol_51_business_creation", "agent_deployment_isolation", "test_birth_flow"}:
        mission_class = "construcao"
    elif top_slug in {"pre_vila_plan_approval", "mission_validation_and_audit"}:
        mission_class = "validacao"
    elif top_slug in {"founder_delegation", "system_delegation"}:
        mission_class = "delegacao"
    elif top_slug in {"health_monitoring", "cost_monitoring"}:
        mission_class = "observabilidade"
    else:
        if any(token in texto for token in ("criar agente", "novo agente", "materializar", "implantar", "onboarding", "vila")):
            mission_class = "construcao"
        elif any(token in texto for token in ("validar", "aprovar", "reprovar", "certificar", "onboarding")):
            mission_class = "validacao"
        elif any(token in texto for token in ("health", "saude", "status", "monitorar", "monitoramento", "logs", "log", "porta", "portas", "uptime")):
            mission_class = "observabilidade"
        else:
            mission_class = "ambigua"

    score = sum(int(item.get("score", 0)) for item in candidates[:3])
    confidence = min(0.95, 0.45 + (0.08 * len(candidates)) + (0.02 * min(score, 10))) if candidates else 0.35

    if mission_class == "construcao":
        required_neurons = ["na7", "na5", "na9", "na2", "na3", "na4", "na6", "na1"]
    elif mission_class == "validacao":
        required_neurons = ["na7", "na5", "na9", "na2", "na6", "na1"]
    elif mission_class == "observabilidade":
        required_neurons = ["na7", "na2", "na1"]
    else:
        required_neurons = ["na7", "na5", "na9", "na2", "na3", "na4", "na6", "na1"]

    effective_neurons = list(required_neurons)
    fast_path = mission_class in {"observabilidade"} and len(candidates) <= 1
    reason_codes = [f"workflow_match:{top_slug or 'none'}", f"workflow_class:{top_class or 'unknown'}"]
    if mission_class == "construcao":
        reason_codes.append("intent_creation")
    elif mission_class == "validacao":
        reason_codes.append("intent_validation")
    elif mission_class == "observabilidade":
        reason_codes.append("intent_observability")
    else:
        reason_codes.append("intent_ambiguous")

    return MissionClassification(
        mission_class=mission_class,
        workflow_class=top_class or "",
        confidence=confidence,
        score=score,
        required_neurons=required_neurons,
        effective_neurons=effective_neurons,
        fast_path=fast_path,
        reason_codes=reason_codes,
        workflow_candidates=candidates,
    )


def _append_neurons(base: list[str], extras: list[str]) -> list[str]:
    for neuron in extras:
        if neuron not in base:
            base.append(neuron)
    return base


def _definir_roteamento_hibrido(classificacao: MissionClassification, descricao: str) -> RoutingDecision:
    """Roteia execução em 3 fases: determinístico por padrão e cognitivo por gatilho."""

    texto = _normalizar_texto(descricao)
    required_neurons = list(_EXECUTOR_BASE_NEURONS)
    trigger_reasons: list[str] = []

    if classificacao.mission_class in {"construcao", "validacao", "delegacao"}:
        _append_neurons(required_neurons, _CONTINUITY_NEURONS)
        trigger_reasons.append("continuidade_funcional")

    if classificacao.mission_class == "ambigua":
        trigger_reasons.append("classe_ambigua")

    if classificacao.confidence < _COGNITIVE_CONFIDENCE_THRESHOLD:
        trigger_reasons.append("confianca_baixa")

    if any(token in texto for token in ("criativo", "criatividade", "narrativa", "design", "persona", "cultura")):
        trigger_reasons.append("sinal_criativo")

    if any(token in texto for token in ("empatia", "conflito", "alinhamento", "relacional", "humano", "comunicacao")):
        trigger_reasons.append("sinal_relacional")

    escalate_to_cognitive = any(
        reason in trigger_reasons
        for reason in ("classe_ambigua", "confianca_baixa", "sinal_criativo", "sinal_relacional")
    )

    if escalate_to_cognitive:
        _append_neurons(required_neurons, _CONTINUITY_NEURONS)
        _append_neurons(required_neurons, _COGNITIVE_NEURONS)
        execution_mode: Literal["deterministico", "cognitivo"] = "cognitivo"
        deterministic_fast_mode = False
        effective_neurons = list(required_neurons)
    else:
        execution_mode = "deterministico"
        deterministic_fast_mode = True
        effective_neurons = list(_EXECUTOR_BASE_NEURONS)
        if not trigger_reasons:
            trigger_reasons.append("sem_gatilhos_cognitivos")

    return RoutingDecision(
        execution_mode=execution_mode,
        deterministic_fast_mode=deterministic_fast_mode,
        required_neurons=required_neurons,
        effective_neurons=effective_neurons,
        trigger_reasons=trigger_reasons,
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    global dna, cpf_instance, qdrant_client, disc_proposito, _tarefas_estado

    logger.info("=" * 60)
    logger.info("🔵 ARQUITETO INICIALIZANDO — construtor da civilização [%s]", _boot_tag())
    logger.info("=" * 60)
    logger.info("=============================================================")
    logger.info("🟦 NEXUS AGENT INICIALIZANDO: arquiteto")
    logger.info("=============================================================")

    dna_path = Path(__file__).parent / "dna.yaml"
    with open(dna_path, "r", encoding="utf-8") as f:
        dna = yaml.safe_load(f)
    logger.info(f"DNA carregado: {dna['name']}")

    disc_proposito = await _garantir_disc_proposito()
    _tarefas_estado = _carregar_tarefas()
    dna["disco_proposito"] = disc_proposito
    logger.info(
        "Disco de propósito carregado: %s",
        disc_proposito.get("purpose", {}).get("current_focus", ""),
    )

    qdrant_host = os.getenv("QDRANT_HOST", "http://localhost:6333")
    qdrant_client = QdrantClient(url=qdrant_host, timeout=10)
    na5_memoria.ensure_collection(qdrant_client)

    langfuse = None
    pk = os.getenv("LANGFUSE_PUBLIC_KEY", "")
    sk = os.getenv("LANGFUSE_SECRET_KEY", "")
    host = os.getenv("LANGFUSE_HOST", "http://nexus-langfuse:3000")
    if pk and sk:
        langfuse = Langfuse(public_key=pk, secret_key=sk, host=host)
        logger.info("[system.init] ✓ Langfuse tracing ativo (%s)", host)
    else:
        logger.warning("[system.init] ⚠ Langfuse sem chaves - tracing desabilitado")

    cpf_instance = CPF(dna, qdrant_client, langfuse)
    logger.info("[system.init] ✓ DNA Lab: Calibrado (cosmologia_nucleo)")
    logger.info("[system.init] ✓ Disco: Mapeado (%s)", _DISC_PROPOSITO_PATH.as_posix())
    logger.info("[system.init] ✓ Qdrant: Conectado")
    logger.info("[system.init] ✓ CPF: Runtime ativo")
    logger.info("✓ CPF (LangGraph) construído. Modelo: %s", dna.get("cpf_modelo_inicial", "desconhecido"))
    logger.info("Pipeline: NA7→NA5→NA9→[NA2,NA3,NA4,NA6]→NA1")
    logger.info("=" * 60)
    logger.info("🟦 ARQUITETO ATIVO — Pronto para criar agentes. API:8100 [%s]", _boot_tag())
    logger.info("=" * 60)
    logger.info("=============================================================")
    logger.info("🟦 AGENTE ATIVO E VIGILANTE")
    logger.info("=============================================================")

    yield

    logger.info("Arquiteto desligando.")


app = FastAPI(
    title="Arquiteto — Nexus Construct",
    description="Fundador 2: cria agentes completos com DNA + 7 NeuroAgentes + API.",
    version="1.0.0",
    lifespan=lifespan,
)


# ── Models ────────────────────────────────────────────────────────────────────

class CriarAgenteRequest(BaseModel):
    nome: str
    tipo: str = "pessoa"                     # pessoa | programa | cosmologia
    proposito: str
    contexto: str = ""
    porta: int = 8200
    ciclos_totais: Optional[int] = 1000      # None para cosmologia/programas
    qi_nivel: str = "medio"                  # baixo | medio | alto | genius
    qe_nivel: str = "medio"
    criatividade: str = "media"
    personalidade: Optional[dict] = None
    missoes_especializadas: list[str] = []
    neuro_weights: Optional[dict] = None
    # DNA extra fields
    extra: Optional[dict[str, Any]] = None


class MissaoRequest(BaseModel):
    descricao: str
    modo_execucao: Literal["auto", "sync", "async"] = "auto"
    executar_async: bool | None = None
    task_id: str | None = None
    parent_task_id: str | None = None
    root_task_id: str | None = None
    requested_by: str = "flynn"
    owned_by: str = "arquiteto"


class HostExecRequest(BaseModel):
    comando: list[str] | str
    cwd: Optional[str] = None
    timeout_seconds: Optional[int] = 30


async def _executar_checagem_observabilidade() -> dict:
    """Executa checks objetivos de observabilidade para retorno no próprio POST /missao."""

    health_targets = [
        "http://localhost:8100/health",
        "http://founder-oracle:8101/health",
        "http://founder-caretaker:9002/health",
        "http://genysis-story:8001/health",
        "http://person-researcher:8002/health",
    ]

    async with httpx.AsyncClient(timeout=5.0) as client:
        endpoint_results: list[dict] = []
        for url in health_targets:
            try:
                response = await client.get(url)
                body: dict | str
                try:
                    body = response.json()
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

    try:
        proc = await asyncio.create_subprocess_exec(
            "docker",
            "compose",
            "-f",
            "infra/docker-compose.yml",
            "ps",
            "--format",
            "json",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await proc.communicate()
        compose_lines = [line.strip() for line in stdout.decode("utf-8", errors="ignore").splitlines() if line.strip()]
        containers = []
        for line in compose_lines:
            try:
                payload = json.loads(line)
                containers.append(
                    {
                        "name": payload.get("Name") or payload.get("Names"),
                        "service": payload.get("Service"),
                        "state": payload.get("State"),
                        "status": payload.get("Status"),
                    }
                )
            except Exception:
                continue
        compose_result = {
            "ok": proc.returncode == 0,
            "exit_code": proc.returncode,
            "containers": containers,
            "stderr": stderr.decode("utf-8", errors="ignore")[:300] if proc.returncode != 0 else "",
        }
    except Exception as exc:
        compose_result = {
            "ok": False,
            "exit_code": None,
            "containers": [],
            "stderr": str(exc),
        }

    endpoints_ok = all(item.get("ok", False) for item in endpoint_results)
    zelador_payload = next(
        (
            item.get("body", {})
            for item in endpoint_results
            if item.get("url") == "http://founder-caretaker:9002/health" and isinstance(item.get("body"), dict)
        ),
        {},
    )
    zelador_infra_ok = str(zelador_payload.get("infraestrutura", "")).lower() == "saudavel"
    compose_available = bool(compose_result.get("ok"))
    overall_ok = endpoints_ok and (compose_available or zelador_infra_ok)

    return {
        "tipo": "observabilidade_sync",
        "ok": overall_ok,
        "health_checks": endpoint_results,
        "docker_compose_ps": compose_result,
        "fallback_zelador": {
            "ok": zelador_infra_ok,
            "infraestrutura": zelador_payload.get("infraestrutura"),
            "servicos_up": zelador_payload.get("servicos_up"),
            "servicos_total": zelador_payload.get("servicos_total"),
            "motivo": "usado quando docker compose não está disponível no runtime do Arquiteto",
        },
    }


def _resolver_modo_execucao(req: MissaoRequest, classificacao: MissionClassification, roteamento: RoutingDecision) -> Literal["sync", "async"]:
    # Compatibilidade com payload legado usado nos demais agentes.
    if req.executar_async is not None:
        return "async" if req.executar_async else "sync"
    if req.modo_execucao == "sync":
        return "sync"
    if req.modo_execucao == "async":
        return "async"
    if classificacao.mission_class == "observabilidade" and roteamento.deterministic_fast_mode:
        return "sync"
    return "async"


async def _processar_missao(
    missao_id: str,
    descricao: str,
    classificacao: MissionClassification,
    roteamento: RoutingDecision,
    inicio_perf: float,
    task_context: dict[str, Any],
) -> dict:
    execucao: dict = {"tipo": "nenhuma", "ok": True, "motivo": "sem ação operacional síncrona para esta missão"}
    try:
        resultado = await cpf_instance.executar(
            descricao,
            required_neurons=roteamento.required_neurons,
            mission_class=classificacao.mission_class,
            deterministic_fast_mode=roteamento.deterministic_fast_mode,
        )
    except TypeError:
        resultado = await cpf_instance.executar(descricao)

    if classificacao.mission_class == "observabilidade" and roteamento.deterministic_fast_mode:
        execucao = await _executar_checagem_observabilidade()

    tempo_total_ms = int((time.perf_counter() - inicio_perf) * 1000)
    tokens_cpf = int(resultado.get("tokens_cpf", 0) or 0)
    tokens_breakdown = _token_usage_info(resultado)
    logger.info(
        "[Arquiteto] ✅ Missão [%s] concluída. Tempo: %sms. Tokens: %s (prompt=%s completion=%s origem=%s)",
        missao_id,
        tempo_total_ms,
        tokens_cpf,
        tokens_breakdown.get("prompt_tokens", 0),
        tokens_breakdown.get("completion_tokens", 0),
        _token_info(tokens_cpf).get("origem", "desconhecida"),
    )
    logger.info("[Arquiteto] Missão [%s] tempo total: %sms", missao_id, tempo_total_ms)

    task_record = build_task_record(
        task_context=task_context,
        title=f"Missão Arquiteto {missao_id}",
        description=descricao,
        status="completed",
        priority="media",
        current_role="executor",
        acceptance_criteria=["resposta da missão registrada"],
        evidence=[{"type": "log", "reference": f"missao:{missao_id}"}],
        summary="Missão concluída",
        status_note="completed",
        next_action="aguardar próxima missão",
    )
    _registrar_tarefa(task_record)
    await _atualizar_disc_work(task_context, "completed")

    payload = {
        "status": "sucesso",
        "missao_id": missao_id,
        "resposta": resultado.get("resposta", ""),
        "na_ativos": resultado.get("na_ativos", []),
        "tempo_total_ms": tempo_total_ms,
        "tokens_cpf": tokens_cpf,
        "token_usage": tokens_breakdown,
        "tokens_info": _token_info(tokens_cpf),
        "tokens_breakdown": tokens_breakdown,
        "classificacao": asdict(classificacao),
        "roteamento": asdict(roteamento),
        "execucao": execucao,
        "disco_proposito": disc_proposito,
        "task_context": task_context,
    }
    _registrar_ultima_execucao(payload)
    return payload


async def _executar_missao_async(
    missao_id: str,
    descricao: str,
    classificacao: MissionClassification,
    roteamento: RoutingDecision,
    task_context: dict[str, Any],
) -> None:
    _missoes_async[missao_id] = {
        **_missoes_async.get(missao_id, {}),
        "status": "em_execucao",
        "started_at": datetime.now().isoformat(),
    }
    inicio_perf = time.perf_counter()
    try:
        result = await _processar_missao(missao_id, descricao, classificacao, roteamento, inicio_perf, task_context)
        _missoes_async[missao_id] = {
            **_missoes_async.get(missao_id, {}),
            "status": "concluida",
            "finished_at": datetime.now().isoformat(),
            "resultado": result,
        }
    except Exception as exc:
        logger.exception("[Arquiteto] ❌ Missão async [%s] falhou: %s", missao_id, exc)
        task_record = build_task_record(
            task_context=task_context,
            title=f"Missão Arquiteto {missao_id}",
            description=descricao,
            status="failed",
            priority="media",
            current_role="executor",
            acceptance_criteria=["registrar falha com contexto"],
            evidence=[{"type": "log", "reference": f"missao:{missao_id}"}],
            summary="Missão falhou",
            status_note="failed",
            blocker_reason=str(exc),
            next_action="reanalisar rota da missão",
        )
        _registrar_tarefa(task_record)
        await _atualizar_disc_work(task_context, "blocked", blockers=[str(exc)])
        _missoes_async[missao_id] = {
            **_missoes_async.get(missao_id, {}),
            "status": "falha",
            "finished_at": datetime.now().isoformat(),
            "erro": str(exc),
        }


# ── Endpoints ─────────────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    return {
        "status": "vivo",
        "agente": "arquiteto",
        "tipo": "cosmologia",
        "disco_proposito": disc_proposito.get("purpose", {}).get("current_focus", ""),
        "timestamp": datetime.now().isoformat(),
    }


@app.get("/ultima-execucao")
async def ultima_execucao():
    if not _ultima_execucao:
        raise HTTPException(status_code=404, detail="Nenhuma execução registrada.")

    tarefas = list(_tarefas_estado.values())
    counts: dict[str, int] = {}
    for item in tarefas:
        status = str(item.get("status", "unknown"))
        counts[status] = counts.get(status, 0) + 1

    return JSONResponse(
        {
            **_ultima_execucao,
            "task_metrics": {
                "total": len(tarefas),
                "by_status": counts,
            },
        }
    )


@app.get("/disco-proposito")
async def get_disco_proposito():
    """Return the Arquiteto purpose disc."""

    return JSONResponse({"status": "ok", "disco_proposito": disc_proposito or _ler_disc_proposito()})


@app.post("/executar-host")
async def executar_host(req: HostExecRequest):
    """Executa comando no host/processo do Arquiteto, sujeito a policy de segurança."""

    if not host_exec_enabled():
        raise HTTPException(status_code=403, detail="Execução de comandos desabilitada.")

    try:
        resultado = executar_comando_host(
            req.comando,
            cwd=req.cwd,
            timeout_seconds=req.timeout_seconds or 30,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    logger.info("[Arquiteto] Comando host executado: %s", resultado.comando)
    return JSONResponse({"status": "executado", **resultado.as_dict()})


@app.patch("/disco-proposito")
async def atualizar_disco_proposito(req: DiscoPropositoRequest):
    """Update the Arquiteto purpose disc focus and initiative."""

    disc = await _atualizar_disc_proposito(req.current_focus, req.initiative, req.contexto)
    return JSONResponse({"status": "ok", "disco_proposito": disc})


@app.post("/criar-agente")
async def criar_agente(req: CriarAgenteRequest):
    """
    Cria um novo agente completo:
    1. Monta o dna.yaml com os parâmetros recebidos
    2. Gera os 7 arquivos NeuroAgentes via NeuroGenerator
    3. Gera api.py + requirements.txt + cpf.py
    4. Notifica Zelador para registrar o novo agente
    5. Retorna lista de arquivos criados
    """
    from shared.arquiteto.neuro_generator import NeuroGenerator

    inicio_perf = time.perf_counter()
    nome_final = _resolver_nome_agente(req.nome, req.tipo)
    porta_final = _resolver_porta(req.porta, req.tipo)
    classificacao = _classificar_intencao(nome_final, req.proposito, req.contexto)
    await _atualizar_disc_proposito(
        current_focus=f"Materializar agente {nome_final} ({req.tipo})",
        initiative=f"Tomar iniciativa para criar {req.tipo} alinhado ao propósito validado.",
        contexto=req.contexto,
    )
    logger.info(f"[Arquiteto] Criando agente: {nome_final} (tipo={req.tipo}, porta={porta_final})")
    logger.info(
        "[Arquiteto] Classificação: class=%s | workflow_class=%s | effective_neurons=%s | confidence=%.2f | score=%s",
        classificacao.mission_class,
        classificacao.workflow_class,
        ",".join(classificacao.effective_neurons),
        classificacao.confidence,
        classificacao.score,
    )

    validacao_oraculo = await _validar_proposito_com_oraculo(
        nome=nome_final,
        proposito=req.proposito,
        contexto=req.contexto,
    )
    if not validacao_oraculo.get("aprovado", False):
        return JSONResponse(
            status_code=400,
            content={
                "status": "bloqueado_por_oraculo",
                "motivo": "validação de propósito reprovada",
                "agente": nome_final,
                "validacao_oraculo": validacao_oraculo,
                "timestamp": datetime.now().isoformat(),
            },
        )

    # Montar DNA completo
    agente_dna = {
        "name": nome_final,
        "tipo": req.tipo,
        "subtipo": "pessoa" if req.tipo == "pessoa" else req.tipo,
        "encarnacao_atual": 1,
        "ciclos_totais": req.ciclos_totais,
        "ciclos_restantes": req.ciclos_totais,
        "legado_score": 0.0,
        "casa": f"vila_{nome_final}" if req.tipo == "pessoa" else "cosmologia_nucleo",
        "territorio": nome_final,
        "proposito": req.proposito,
        "porta": porta_final,
        "qi_nivel": req.qi_nivel,
        "qe_nivel": req.qe_nivel,
        "criatividade": req.criatividade,
        "cpf_modelo_inicial": _modelo_para_qi(req.qi_nivel),
        "neuro_weights": req.neuro_weights or _default_weights(),
        "modelos_neuro": {
            "na2": "deepseek-coder:6.7b",
            "na3": "mistral:7b",
            "na4": "qwen2.5:7b",
            "na6": "phi3:mini",
        },
        "akashico_collection": f"akashico_{nome_final}",
        "missoes_especializadas": req.missoes_especializadas,
    }

    if req.personalidade:
        agente_dna["personalidade"] = req.personalidade

    if req.extra:
        agente_dna.update(req.extra)

    # Gerar todos os arquivos via NeuroGenerator
    try:
        generator = NeuroGenerator()
        resultado = await generator.generate_all(nome_final, agente_dna)
    except Exception as e:
        logger.error(f"[Arquiteto] Erro ao gerar agente {nome_final}: {e}")
        raise HTTPException(status_code=500, detail=f"Erro na geração: {str(e)}")

    # Gerar cpf.py (cópia do template de cpf)
    cpf_gerado = await _gerar_cpf(nome_final, agente_dna)

    # Registrar nascimento no Obsidian vault
    await _registrar_obsidian(nome_final, agente_dna)

    # Arquiteto aciona Zelador para implantar o agente
    implantacao = await _solicitar_implantacao_zelador(
        nome=nome_final,
        tipo=req.tipo,
        porta=porta_final,
    )

    return JSONResponse({
        "status": "criado",
        "agente": nome_final,
        "tipo": req.tipo,
        "porta": porta_final,
        "validacao_oraculo": validacao_oraculo,
        "classificacao": asdict(classificacao),
        "workflow_candidates": classificacao.workflow_candidates,
        "arquivos_criados": resultado["total_files"] + (1 if cpf_gerado else 0),
        "disc_file": resultado.get("disc_file"),
        "disco_proposito": disc_proposito,
        "neuro_files": resultado["neuro_files"],
        "dna_file": resultado["dna_file"],
        "api_file": resultado["api_file"],
        "cpf_file": cpf_gerado,
        "implantacao": implantacao,
        "tempo_total_ms": int((time.perf_counter() - inicio_perf) * 1000),
        "proximo_passo": f"Aguardar implantação do Zelador e validar http://localhost:{porta_final}/health",
        "timestamp": datetime.now().isoformat(),
    })


@app.post("/missao")
async def receber_missao(req: MissaoRequest):
    """Missão de design livre para o Arquiteto processar."""
    if not req.descricao or len(req.descricao.strip()) < 3:
        raise HTTPException(status_code=400, detail="Missão inválida.")

    missao_id = _next_missao_id()
    logger.info("=============================================================")
    logger.info("🚀 INICIO DA MISSAO")
    logger.info("=============================================================")
    logger.info("[API-Arquiteto] [TRACE] api_id=%s", missao_id)
    task_context = build_task_context(
        mission_id=missao_id,
        requested_by=req.requested_by,
        owned_by=req.owned_by,
        incoming_task_id=req.task_id,
        incoming_parent_task_id=req.parent_task_id,
        incoming_root_task_id=req.root_task_id,
    )
    task_record = build_task_record(
        task_context=task_context,
        title=f"Missão Arquiteto {missao_id}",
        description=req.descricao,
        status="in_progress",
        priority="media",
        current_role="executor",
        acceptance_criteria=["resposta da missão registrada"],
        evidence=[{"type": "log", "reference": f"missao:{missao_id}"}],
        summary="Missão iniciada",
        status_note="in_progress",
        next_action="executar pipeline da missão",
    )
    _registrar_tarefa(task_record)
    await _atualizar_disc_work(task_context, "in_progress")
    inicio_perf = time.perf_counter()
    classificacao = _classificar_intencao("", req.descricao, "")
    roteamento = _definir_roteamento_hibrido(classificacao, req.descricao)
    pipeline = "fast-path" if roteamento.deterministic_fast_mode else "cpf-completo"
    logger.info(
        "[API-Arquiteto] [REQ] api_id=%s task_id=%s parent_task_id=%s classe=%s pipeline=%s prioridade=%s missao=\"%s\"",
        missao_id,
        task_context.get("task_id", "-"),
        task_context.get("parent_task_id", "-"),
        classificacao.mission_class,
        pipeline,
        "n/a",
        " ".join((req.descricao or "").split())[:240],
    )
    logger.info("[MISSION.TEXT] MISSAO_INTEGRAL_BEGIN")
    for linha in req.descricao.splitlines() or [req.descricao]:
        logger.info(linha)
    logger.info("[MISSION.TEXT] MISSAO_INTEGRAL_END")
    logger.info(
        "[Arquiteto] Classificação: class=%s | workflow_class=%s | effective_neurons=%s | required_neurons=%s | confidence=%.2f | score=%d",
        classificacao.mission_class,
        classificacao.workflow_class or "unknown",
        ",".join(roteamento.effective_neurons) or "-",
        ",".join(roteamento.required_neurons) or "-",
        classificacao.confidence,
        classificacao.score,
    )
    logger.info(
        "[Arquiteto] Roteamento: modo=%s | mission_class=%s | fast_path=%s | gatilhos=%s",
        roteamento.execution_mode,
        classificacao.mission_class,
        roteamento.deterministic_fast_mode,
        ",".join(roteamento.trigger_reasons) or "-",
    )
    await _atualizar_disc_proposito(
        current_focus=f"Processar missão: {req.descricao}",
        initiative="Tomar iniciativa para orientar a criação com propósito e viabilidade.",
        contexto=req.descricao,
    )
    modo_execucao = _resolver_modo_execucao(req, classificacao, roteamento)
    logger.info("[Arquiteto] Dispatch: modo_execucao=%s | solicitado=%s", modo_execucao, req.modo_execucao)

    try:
        if modo_execucao == "async":
            _missoes_async[missao_id] = {
                "status": "na_fila",
                "created_at": datetime.now().isoformat(),
                "descricao": req.descricao,
                "classificacao": asdict(classificacao),
                "roteamento": asdict(roteamento),
                "task_context": task_context,
            }
            asyncio.create_task(_executar_missao_async(missao_id, req.descricao, classificacao, roteamento, task_context))
            logger.info(
                "[API-Arquiteto] [DONE] api_id=%s task_id=%s parent_task_id=%s pipeline=%s tempo_ms=%s status=%s",
                missao_id,
                task_context.get("task_id", "-"),
                task_context.get("parent_task_id", "-"),
                pipeline,
                0,
                "aceita_async",
            )
            logger.info("=============================================================")
            logger.info("🏁 FIM DA MISSAO")
            logger.info("=============================================================")
            logger.info("[API-Arquiteto] [TRACE] api_id=%s", missao_id)
            return JSONResponse(
                status_code=202,
                content={
                    "status": "aceita",
                    "missao_id": missao_id,
                    "modo_execucao": "async",
                    "status_url": f"/missoes/{missao_id}",
                    "classificacao": asdict(classificacao),
                    "roteamento": asdict(roteamento),
                    "task_context": task_context,
                },
            )

        payload = await _processar_missao(missao_id, req.descricao, classificacao, roteamento, inicio_perf, task_context)
        payload["modo_execucao"] = "sync"
        logger.info(
            "[API-Arquiteto] [DONE] api_id=%s task_id=%s parent_task_id=%s pipeline=%s tempo_ms=%s status=%s",
            missao_id,
            task_context.get("task_id", "-"),
            task_context.get("parent_task_id", "-"),
            pipeline,
            payload.get("tempo_total_ms", 0),
            payload.get("status", "sucesso"),
        )
        logger.info("=============================================================")
        logger.info("🏁 FIM DA MISSAO")
        logger.info("=============================================================")
        logger.info("[API-Arquiteto] [TRACE] api_id=%s", missao_id)
        return JSONResponse(payload)
    except Exception as e:
        logger.exception("[Arquiteto] ❌ Missão [%s] falhou: %s", missao_id, e)
        task_record = build_task_record(
            task_context=task_context,
            title=f"Missão Arquiteto {missao_id}",
            description=req.descricao,
            status="failed",
            priority="media",
            current_role="executor",
            acceptance_criteria=["registrar falha com contexto"],
            evidence=[{"type": "log", "reference": f"missao:{missao_id}"}],
            summary="Missão falhou",
            status_note="failed",
            blocker_reason=str(e),
            next_action="reanalisar rota da missão",
        )
        _registrar_tarefa(task_record)
        await _atualizar_disc_work(task_context, "blocked", blockers=[str(e)])
        logger.info("=============================================================")
        logger.info("🏁 FIM DA MISSAO")
        logger.info("=============================================================")
        logger.info("[API-Arquiteto] [TRACE] api_id=%s", missao_id)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/missoes/{missao_id}")
async def status_missao(missao_id: str):
    payload = _missoes_async.get(missao_id)
    if payload is None:
        raise HTTPException(status_code=404, detail="Missão não encontrada.")
    return JSONResponse({"missao_id": missao_id, **payload})


@app.get("/tarefas/{task_id}")
async def status_tarefa(task_id: str):
    payload = _tarefas_estado.get(task_id)
    if payload is None:
        raise HTTPException(status_code=404, detail="Tarefa não encontrada.")
    return JSONResponse(payload)


@app.get("/tarefas")
async def listar_tarefas(limit: int = 20):
    """Lista tarefas recentes para auditoria operacional."""
    limit = max(1, min(limit, 200))
    tarefas = list(_tarefas_estado.values())
    tarefas.sort(key=lambda item: item.get("updated_at", ""), reverse=True)
    counts: dict[str, int] = {}
    for item in tarefas:
        status = str(item.get("status", "unknown"))
        counts[status] = counts.get(status, 0) + 1
    return JSONResponse(
        {
            "total": len(tarefas),
            "task_metrics": {"total": len(tarefas), "by_status": counts},
            "items": tarefas[:limit],
        }
    )


@app.get("/dna")
async def retornar_dna():
    return dna


@app.get("/workflows")
async def listar_workflows(scope: str | None = None, workflow_class: str | None = None):
    """Lista o catálogo formal de workflows do Nexus para apoiar o Arquiteto."""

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
    """Retorna workflows candidatos para um texto livre do Arquiteto."""

    matches = [] if FORCE_COGNITIVE_MODE else [workflow_match_to_dict(match) for match in match_workflows(descricao, limit=limit)]
    return JSONResponse(
        {
            "status": "ok",
            "descricao": descricao,
            "matches": matches,
        }
    )


# ── Helpers ───────────────────────────────────────────────────────────────────

def _modelo_para_qi(qi_nivel: str) -> str:
    """CPF model selection based on qi_nivel."""
    if _usa_ollama_direto():
        return {
            "baixo": "phi3:mini",
            "medio": "mistral:7b",
            "alto": "qwen2.5:7b",
            "genius": "qwen2.5:7b",
        }.get(qi_nivel, "mistral:7b")

    return {
        "baixo": "phi3:mini",
        "medio": "mistral:7b",
        "alto": "qwen2.5:7b",
        "genius": "qwen2.5:7b",
    }.get(qi_nivel, "mistral:7b")


def _default_weights() -> dict:
    return {
        "na1_cpf": 0.40,
        "na2_technical": 0.25,
        "na3_intuitive": 0.15,
        "na4_emotional": 0.10,
        "na5_memory": 0.05,
        "na6_executor": 0.05,
        "na7_primitive": 1.00,
    }


def _resolver_nome_agente(nome_sugerido: str, tipo: str) -> str:
    """Resolve nome final do agente; para pedidos genéricos gera próximo AgenteTesteNN."""
    nome_limpo = (nome_sugerido or "").strip()
    if tipo != "pessoa":
        return nome_limpo or "AgenteSistema"

    if nome_limpo and not re.fullmatch(r"agente(?:teste|test|dna)?", nome_limpo, flags=re.IGNORECASE):
        return nome_limpo

    agents_root = _agents_root()
    maior = 0
    if agents_root.exists():
        for child in agents_root.iterdir():
            if not child.is_dir():
                continue
            match = re.fullmatch(r"AgenteTeste(\d+)", child.name)
            if match:
                maior = max(maior, int(match.group(1)))

    return f"AgenteTeste{maior + 1:02d}"


def _portas_em_uso() -> set[int]:
    """Lista portas já declaradas nos DNAs de agentes existentes."""
    portas: set[int] = set()
    agents_root = _agents_root()
    if not agents_root.exists():
        return portas

    for dna_file in agents_root.rglob("dna.yaml"):
        try:
            with open(dna_file, "r", encoding="utf-8") as handle:
                payload = yaml.safe_load(handle) or {}
            porta = payload.get("porta")
            if isinstance(porta, int) and porta > 0:
                portas.add(porta)
        except Exception:
            continue

    return portas


def _resolver_porta(porta_sugerida: int, tipo: str) -> int:
    """Resolve porta final de forma autônoma quando não vier explícita."""
    portas_usadas = _portas_em_uso()

    if porta_sugerida > 0 and porta_sugerida not in portas_usadas:
        return porta_sugerida

    if tipo == "pessoa":
        for porta in range(5002, 6000):
            if porta not in portas_usadas:
                return porta
    elif tipo == "programa":
        for porta in range(9007, 10000):
            if porta not in portas_usadas:
                return porta
    else:
        for porta in range(8200, 9000):
            if porta not in portas_usadas:
                return porta

    raise HTTPException(status_code=503, detail="Nenhuma porta livre encontrada para implantação")


def _agents_root() -> Path:
    """Resolve writable agents root in container or local workspace."""
    configured = os.getenv("NEXUS_AGENTS_ROOT")
    if configured:
        return Path(configured)

    for candidate in (Path("/app/agents"), Path("/agents"), project_root / "agents"):
        if candidate.exists():
            return candidate

    return project_root / "agents"


async def _gerar_cpf(agent_name: str, agente_dna: dict) -> Optional[str]:
    """Copies the CPF template to the new agent's directory."""
    try:
        tipo = agente_dna.get("tipo", "pessoa")
        agents_root = _agents_root()
        if tipo == "cosmologia":
            agent_dir = agents_root / "cosmology" / agent_name
        elif tipo == "programa":
            agent_dir = agents_root / "programas" / agent_name
        else:
            agent_dir = agents_root / agent_name

        # Read the Arquiteto's own cpf.py as a template base
        cpf_template = Path(__file__).parent / "cpf.py"
        if not cpf_template.exists():
            return None

        cpf_content = cpf_template.read_text(encoding="utf-8")
        # Adapt: change 'missao_arquiteto' trace name to the agent's name
        cpf_content = cpf_content.replace(
            '"missao_arquiteto"',
            f'"missao_{agent_name}"',
        )
        # Remove the agente_alvo field (only Arquiteto needs it)
        # Keep it generic — the template already works for standard agents

        cpf_file = agent_dir / "cpf.py"
        cpf_file.write_text(cpf_content, encoding="utf-8")
        return str(cpf_file)
    except Exception as e:
        logger.warning(f"[Arquiteto] Erro ao gerar cpf.py para {agent_name}: {e}")
        return None


async def _registrar_obsidian(nome: str, agente_dna: dict) -> None:
    """Registra nascimento do agente no Obsidian vault (infra/obsidian/) via ObsidianWriter."""
    try:
        from shared.obsidian.obsidian_writer import ObsidianWriter
        obs = ObsidianWriter()
        await obs.registrar_nascimento(nome, agente_dna)
        logger.info(f"[Arquiteto] Obsidian: nascimento de '{nome}' registrado.")
    except Exception as e:
        logger.warning(f"[Arquiteto] Erro ao registrar no Obsidian: {e}")


async def _notificar_zelador(nome: str, url: str) -> None:
    """Notifica Zelador para registrar o novo agente no mapa de monitoramento."""
    import httpx
    zelador_url = os.getenv("ZELADOR_URL", "http://localhost:9002")
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            await client.post(
                f"{zelador_url}/registrar-agente",
                params={"nome": nome, "url": url},
            )
        logger.info(f"[Arquiteto] Zelador notificado: {nome} registrado.")
    except Exception as e:
        logger.warning(f"[Arquiteto] Zelador indisponível para registrar {nome}: {e}")


async def _solicitar_implantacao_zelador(nome: str, tipo: str, porta: int) -> dict:
    """Solicita ao Zelador a implantação do agente recém-criado."""
    import httpx

    zelador_url = os.getenv("ZELADOR_URL", "http://nexus-zelador:9002")
    payload = {
        "nome": nome,
        "tipo": tipo,
        "porta": porta,
    }

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(f"{zelador_url}/implantar-agente", json=payload)
            try:
                body = response.json()
            except Exception:
                body = {"raw": response.text}

        return {
            "status_code": response.status_code,
            "ok": response.is_success,
            "destino": "zelador",
            "url": zelador_url,
            "resposta": body,
        }
    except Exception as exc:
        logger.warning(f"[Arquiteto] Falha ao solicitar implantação ao Zelador: {exc}")
        return {
            "status_code": 0,
            "ok": False,
            "destino": "zelador",
            "url": zelador_url,
            "erro": str(exc),
        }


async def _validar_proposito_com_oraculo(nome: str, proposito: str, contexto: str) -> dict:
    """Consulta o Oráculo antes da materialização de qualquer agente."""
    oraculo_url = os.getenv("ORACULO_URL", "http://founder-oracle:8101")
    oraculo_timeout_seconds = float(os.getenv("ARQUITETO_ORACULO_TIMEOUT_SECONDS", "75"))
    max_tentativas = int(os.getenv("ARQUITETO_ORACULO_MAX_RETRIES", "2"))
    fallback_urls = [
        oraculo_url,
        "http://founder-oracle:8101",
        "http://oraculo:8101",
    ]
    urls_ordenadas: list[str] = []
    for candidate in fallback_urls:
        normalized = candidate.rstrip("/")
        if normalized and normalized not in urls_ordenadas:
            urls_ordenadas.append(normalized)

    payload = {
        "nome": nome,
        "proposito": proposito,
        "contexto": contexto,
    }

    ultimo_erro = ""
    ultimo_url = urls_ordenadas[0] if urls_ordenadas else oraculo_url
    for tentativa in range(1, max_tentativas + 1):
        for url in urls_ordenadas:
            ultimo_url = url
            try:
                async with httpx.AsyncClient(timeout=oraculo_timeout_seconds) as client:
                    response = await client.post(f"{url}/validar-proposito", json=payload)
                    body = response.json() if response.content else {}

                if response.status_code >= 400:
                    detalhe = body if isinstance(body, dict) else {"detail": str(body)}
                    ultimo_erro = str(detalhe)[:500]
                    continue

                return {
                    "aprovado": bool(body.get("aprovado", False)),
                    "avaliacao": body.get("avaliacao", ""),
                    "justificativa": body.get("justificativa", ""),
                    "raw": body,
                }
            except Exception as exc:
                ultimo_erro = str(exc).strip() or exc.__class__.__name__
                logger.warning(
                    "[Arquiteto] Falha ao consultar Oráculo (tentativa %s/%s, url=%s): %s",
                    tentativa,
                    max_tentativas,
                    url,
                    ultimo_erro,
                )
                continue

    raise HTTPException(
        status_code=503,
        detail={
            "status": "falha_validacao_oraculo",
            "mensagem": "Oráculo indisponível para validar propósito",
            "oraculo_url": ultimo_url,
            "erro": ultimo_erro,
        },
    )


if __name__ == "__main__":
    import uvicorn
    access_log_enabled = os.getenv("NEXUS_UVICORN_ACCESS_LOG", "false").strip().lower() in {"1", "true", "yes", "on"}
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("ARQUITETO_PORT", "8100")), access_log=access_log_enabled)
