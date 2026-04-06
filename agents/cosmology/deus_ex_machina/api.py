"""API REST do Deus Ex Machina — FastAPI na porta 8114.
Fundador 4: governança dos Programas com baseline operacional sincronizado.
"""
from __future__ import annotations

import asyncio
import logging
import os
import re
import sys
import time
from contextlib import asynccontextmanager
from copy import deepcopy
from datetime import datetime
from pathlib import Path
from typing import Any, Optional
from uuid import uuid4

import httpx
import yaml
from dotenv import load_dotenv
from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.responses import JSONResponse
from langfuse import Langfuse
from pydantic import BaseModel
from qdrant_client import QdrantClient
from shared.disc import apply_task_to_disc, build_task_context, build_task_record

project_root = Path(__file__).parent.parent.parent.parent
load_dotenv(project_root / ".env")

sys.path.insert(0, str(Path(__file__).parent))

from cpf import CPF
from host_exec import exec_enabled as host_exec_enabled, executar_comando as executar_comando_host
from neuro import na5_memoria

logger = logging.getLogger("dem.api")
logger.setLevel(os.getenv("NEXUS_LOG_LEVEL", "INFO"))


class _DuplicateLogFilter(logging.Filter):
    """Suppress identical log records emitted in a short time window."""

    def __init__(self, window_seconds: float = 1.0) -> None:
        super().__init__()
        self.window_seconds = window_seconds
        self._seen: dict[tuple[int, str], float] = {}

    def filter(self, record: logging.LogRecord) -> bool:
        now = time.monotonic()
        rendered = record.getMessage()
        key = (record.levelno, rendered)
        previous = self._seen.get(key)
        self._seen[key] = now
        if previous is None:
            return True
        return (now - previous) > self.window_seconds


_dedup_filter = _DuplicateLogFilter(window_seconds=1.0)
if not logger.handlers:
    _handler = logging.StreamHandler(stream=sys.stdout)
    _handler.setFormatter(logging.Formatter("%(asctime)s [%(name)s] %(levelname)s: %(message)s"))
    _handler.addFilter(_dedup_filter)
    logger.addHandler(_handler)
else:
    for _handler in logger.handlers:
        _handler.addFilter(_dedup_filter)
logger.propagate = False
logger.setLevel(os.getenv("NEXUS_LOG_LEVEL", "INFO"))


dna: dict[str, Any] = {}
cpf_instance: CPF | None = None
qdrant_client: QdrantClient | None = None

PROGRAMAS: dict[str, dict[str, Any]] = {}
disco_operacional: dict[str, Any] = {}
playbook_local: dict[str, Any] = {}
ultima_execucao: dict[str, Any] = {}
missoes_estado: dict[str, dict[str, Any]] = {}
_tarefas_estado: dict[str, dict[str, Any]] = {}
_missao_lock = asyncio.Lock()

DISC_PATH = Path(__file__).parent / "disc.yaml"
PLAYBOOK_PATH = Path(__file__).parent / "playbook_local.yaml"
TAREFAS_PATH = Path(__file__).parent / "tarefas_log.json"
FORCE_COGNITIVE_MODE = os.getenv("NEXUS_FORCE_COGNITIVE_MISSIONS", "true").strip().lower() in {"1", "true", "yes", "on"}


class MissaoRequest(BaseModel):
    descricao: str
    executar_async: bool = False
    comando: str | list[str] | None = None
    cwd: str | None = None
    timeout_seconds: int = 30
    task_id: str | None = None
    parent_task_id: str | None = None
    root_task_id: str | None = None
    requested_by: str = "flynn"
    owned_by: str = "dem"


class PropositoRequest(BaseModel):
    nome: str
    proposito: str
    justificativa: str


class ConflitRequest(BaseModel):
    programa_a: str
    programa_b: str
    descricao_conflito: str


class AlertaOraculoRequest(BaseModel):
    agente: str
    tipo_alerta: str
    descricao: str
    severidade: str = "medio"
    origem: str = "oraculo"
    timestamp: Optional[str] = None


class HostExecRequest(BaseModel):
    comando: str | list[str]
    cwd: str | None = None
    timeout_seconds: int = 30


def _log_moldura(etapa: str, itens: list[str]) -> None:
    logger.info("┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓")
    logger.info(f"┃ {etapa}")
    for item in itens:
        logger.info(f"┃ {item}")
    logger.info("┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛")


def _default_disc() -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        "agente": "deus_ex_machina",
        "classe": "founder",
        "dominio": "program_governance",
        "identidade": {
            "essencia": "Soberano dos Programas Agentes e guardião da governança operacional.",
            "tom": "Estratégico, direto e verificável.",
        },
        "missao_primaria": {
            "descricao": "Governar Programas, mediar conflitos e garantir continuidade operacional.",
            "responsabilidades": [
                "programas_status",
                "delegacao_programas",
                "mediacao_conflitos",
                "relatorio_neo",
            ],
        },
        "runtime": {
            "preferencia": "local",
            "baseline_modelo_local": "qwen2.5:7b",
        },
        "observabilidade": {
            "telemetria_minima": [
                "tempo_total_ms",
                "tokens_info",
                "tokens_breakdown",
                "classificacao",
                "workflow_candidates",
            ]
        },
    }


def _default_playbook() -> dict[str, Any]:
    return {
        "version": "1.0",
        "rotinas": {
            "deterministica": {
                "keywords": ["status", "health", "programa", "programas", "governanca", "governança", "auditoria"],
                "pipeline": "fast-path",
            },
            "cognitiva": {
                "keywords": ["mediar", "conflito", "estrategia", "estratégia", "propor", "avaliar", "relatorio", "relatório"],
                "pipeline": "cpf-completo",
            },
            "ambigua": {
                "keywords": [],
                "pipeline": "cpf-completo",
            },
        },
    }


def _carregar_yaml_com_autoheal(path: Path, fallback: dict[str, Any]) -> dict[str, Any]:
    if not path.exists():
        path.write_text(yaml.safe_dump(fallback, allow_unicode=True, sort_keys=False), encoding="utf-8")
        return deepcopy(fallback)
    try:
        loaded = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        if not isinstance(loaded, dict):
            raise ValueError("YAML deve ser objeto")
        return loaded
    except Exception as exc:
        logger.warning("[dem.api] Auto-heal ativado para %s: %s", path.name, exc)
        path.write_text(yaml.safe_dump(fallback, allow_unicode=True, sort_keys=False), encoding="utf-8")
        return deepcopy(fallback)


def _classificar_missao(descricao: str) -> dict[str, Any]:
    if FORCE_COGNITIVE_MODE:
        return {
            "mission_class": "cognitiva",
            "llm_required": False,
            "confidence": 1.0,
            "reason_codes": ["feature_flag:nexus_force_cognitive_missions"],
        }

    texto = (descricao or "").strip().lower()
    if not texto:
        return {
            "mission_class": "ambigua",
            "llm_required": True,
            "confidence": 0.0,
            "reason_codes": ["empty_or_invalid_mission"],
        }

    deterministica = ["status", "health", "programa", "programas", "governanca", "governança", "auditoria"]
    cognitiva = ["mediar", "conflito", "estrategia", "estratégia", "propor", "avaliar", "relatorio", "relatório"]

    if any(token in texto for token in deterministica):
        return {
            "mission_class": "deterministica",
            "llm_required": False,
            "confidence": 0.92,
            "reason_codes": ["keyword_operacional"],
        }
    if any(token in texto for token in cognitiva):
        return {
            "mission_class": "cognitiva",
            "llm_required": False,
            "confidence": 0.82,
            "reason_codes": ["keyword_cognitiva"],
        }
    return {
        "mission_class": "ambigua",
        "llm_required": True,
        "confidence": 0.52,
        "reason_codes": ["fallback_ambigua"],
    }


def _workflow_candidates(descricao: str) -> list[str]:
    if FORCE_COGNITIVE_MODE:
        return []

    texto = (descricao or "").lower()
    candidatos: list[str] = []
    for classe, dados in (playbook_local.get("rotinas", {}) or {}).items():
        keywords = dados.get("keywords", []) if isinstance(dados, dict) else []
        if any(keyword in texto for keyword in keywords):
            candidatos.append(classe)
    return candidatos[:3]


def _texto_indica_criacao_programa(texto: str) -> bool:
    base = (texto or "").strip().lower()
    if not base:
        return False
    gatilhos = [
        "agente programa",
        "agente de programa",
        "programa de sistema",
        "criar programa",
        "novo programa",
        "programa novo",
    ]
    return any(gatilho in base for gatilho in gatilhos)


def _extrair_nome_programa(texto: str) -> str:
    base = (texto or "").strip()
    if not base:
        return "calculadora"

    base_norm = base.lower()
    if "calculadora" in base_norm:
        return "calculadora"

    padroes = [
        r"(?:agente\s+)?programa\s+chamad[oa]\s+([a-zA-Z0-9_-]+)",
        r"chamado\s+([a-zA-Z0-9_-]+)",
        r"nome\s*[:=]\s*([a-zA-Z0-9_-]+)",
        r"programa\s+de\s+sistema\s+([a-zA-Z0-9_-]+)",
        r"programa\s+([a-zA-Z0-9_-]+)",
        r"agente\s+programa\s+([a-zA-Z0-9_-]+)",
    ]
    stopwords = {"de", "do", "da", "um", "uma", "novo", "nova", "sistema", "programa", "agente"}
    for padrao in padroes:
        match = re.search(padrao, base, flags=re.IGNORECASE)
        if match:
            nome = match.group(1).strip().lower()
            if nome and nome not in stopwords:
                return nome

    # Mapeia intenção funcional para programa canônico quando não houver nome explícito.
    mapa_intencao = [
        (r"\btraduz(?:ir|ao|a|or)?\b|\btradutor\b", "tradutor"),
        (r"\bpesquis(?:a|ar|ador)?\b", "pesquisador"),
        (r"\barbitr(?:o|agem|ar)?\b", "arbitro"),
        (r"\bcron(?:ica|ica|ista|ologia)?\b", "cronista"),
        (r"\bcontab(?:il|ilidade|ilizar)?\b|\bcontador\b", "contador"),
        (r"\bmatemat(?:ica|ico)?\b|\bsoma\b|\bsubtr(?:acao|air)?\b|\bmultiplic(?:acao|ar)?\b|\bdivis(?:ao|ao|ao)?\b", "calculadora"),
    ]
    for padrao, nome_programa in mapa_intencao:
        if re.search(padrao, base_norm, flags=re.IGNORECASE):
            return nome_programa

    return "programa_novo"


def _montar_payload_criacao_programa(descricao: str) -> dict[str, Any]:
    nome = _extrair_nome_programa(descricao)
    proposito = "Executar operações matemáticas de soma, subtração, multiplicação e divisão."

    return {
        "nome": nome,
        "tipo": "programa",
        "proposito": proposito,
        "contexto": descricao[:2000],
        "porta": 0,
        "qi_nivel": "medio",
        "qe_nivel": "baixo",
        "criatividade": "baixa",
        "missoes_especializadas": ["soma", "subtracao", "multiplicacao", "divisao"],
    }


async def _delegar_criacao_programa_para_arquiteto(payload: dict[str, Any]) -> dict[str, Any]:
    arquiteto_url = os.getenv("ARQUITETO_URL", "http://founder-architect:8100").rstrip("/")
    timeout_seconds = float(os.getenv("DEM_ARQUITETO_CREATE_TIMEOUT_SECONDS", "360"))
    async with httpx.AsyncClient(timeout=timeout_seconds) as client:
        response = await client.post(f"{arquiteto_url}/criar-agente", json=payload)
        try:
            body = response.json()
        except Exception:
            body = {"texto": response.text}

    return {
        "destino": "arquiteto",
        "url": arquiteto_url,
        "status_code": response.status_code,
        "ok": response.is_success,
        "resposta": body,
        "payload": payload,
    }


def _token_info(tokens: int) -> dict[str, Any]:
    local_mode = os.getenv("DEM_USE_OLLAMA_DIRECT", "true").strip().lower() in {"1", "true", "yes", "on"}
    return {
        "tokens_total": int(tokens or 0),
        "origem": "ollama_local" if local_mode else "litellm_gateway",
        "custo_estimado_usd": 0.0 if local_mode else None,
        "observacao": "Telemetria operacional sem custo financeiro direto em modo local.",
    }


def _token_breakdown(tokens: int) -> dict[str, int]:
    total = int(tokens or 0)
    prompt = int(total * 0.7)
    completion = max(total - prompt, 0)
    return {
        "prompt_tokens": prompt,
        "completion_tokens": completion,
        "total_tokens": total,
    }


def _registrar_ultima_execucao(payload: dict[str, Any]) -> None:
    global ultima_execucao
    ultima_execucao = {
        **payload,
        "registrado_em": datetime.now().isoformat(),
    }


def _carregar_tarefas() -> dict[str, dict[str, Any]]:
    if not TAREFAS_PATH.exists():
        return {}
    try:
        data = yaml.safe_load(TAREFAS_PATH.read_text(encoding="utf-8")) or {}
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _salvar_tarefas() -> None:
    try:
        TAREFAS_PATH.write_text(yaml.safe_dump(_tarefas_estado, allow_unicode=True, sort_keys=False), encoding="utf-8")
    except Exception as exc:
        logger.warning("[DEM] Falha ao salvar tarefas: %s", exc)


def _registrar_tarefa(task: dict[str, Any]) -> None:
    _tarefas_estado[task["task_id"]] = task
    _salvar_tarefas()


async def _atualizar_disc_work(task_context: dict[str, Any], status: str, blockers: list[str] | None = None) -> None:
    global disco_operacional
    atualizado = apply_task_to_disc(
        disco_operacional,
        task_context=task_context,
        role="executor",
        status=status,
        blockers=blockers,
        next_checkpoint="mission_update",
        default_report_to="flynn",
        default_max_parallel_tasks=4,
        default_escalation_targets=["flynn", "delphus"],
    )
    disco_operacional = atualizado
    await asyncio.to_thread(
        DISC_PATH.write_text,
        yaml.safe_dump(disco_operacional, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )


def _task_metrics() -> dict[str, Any]:
    total = len(_tarefas_estado)
    counts: dict[str, int] = {}
    for item in _tarefas_estado.values():
        status = str(item.get("status", "unknown"))
        counts[status] = counts.get(status, 0) + 1
    return {
        "total": total,
        "by_status": counts,
    }


async def _registrar_estado_missao(missao_id: str, payload: dict[str, Any]) -> None:
    async with _missao_lock:
        missoes_estado[missao_id] = payload


async def _coletar_status_programas_runtime() -> dict[str, Any]:
    async def check_programa(nome: str, info: dict[str, Any]) -> dict[str, Any]:
        if not info.get("url"):
            return {**info, "nome": nome, "health": "nao_iniciado"}
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                r = await client.get(f"{info['url']}/health")
                return {**info, "nome": nome, "health": "up", "http_code": r.status_code}
        except Exception as exc:
            return {**info, "nome": nome, "health": "down", "erro": str(exc)}

    tasks = [check_programa(nome, info) for nome, info in PROGRAMAS.items()]
    resultados = await asyncio.gather(*tasks) if tasks else []
    status_map = {r["nome"]: r for r in resultados}
    up = sum(1 for r in resultados if r.get("health") == "up")

    return {
        "programas_ativos": up,
        "programas_total": len(PROGRAMAS),
        "programas": status_map,
        "timestamp": datetime.now().isoformat(),
    }


async def _executar_missao(missao_id: str, req: MissaoRequest, task_context: dict[str, Any]) -> dict[str, Any]:
    descricao = (req.descricao or "").strip()
    inicio = time.perf_counter()
    classificacao = _classificar_missao(descricao)
    workflow_candidates = _workflow_candidates(descricao)

    pipeline = "fast-path" if classificacao["mission_class"] == "deterministica" else "governanca-cpf"
    texto = descricao.lower()

    payload_base: dict[str, Any] = {
        "missao_id": missao_id,
        "descricao": descricao,
        "pipeline": pipeline,
        "classificacao": classificacao,
        "workflow_candidates": workflow_candidates,
        "task_context": task_context,
    }

    try:
        if req.comando:
            resultado_exec = await asyncio.to_thread(
                executar_comando_host,
                req.comando,
                req.cwd,
                int(req.timeout_seconds or 30),
            )
            resultado = resultado_exec.as_dict()
            acao = "executar_host"
        elif _texto_indica_criacao_programa(descricao):
            payload_criacao = _montar_payload_criacao_programa(descricao)
            resultado = await _delegar_criacao_programa_para_arquiteto(payload_criacao)
            acao = "delegar_criacao_programa_arquiteto"
        elif classificacao["mission_class"] == "deterministica":
            resultado = await _coletar_status_programas_runtime()
            acao = "diagnostico_programas"
        elif "relatorio" in texto or "relatório" in texto:
            resposta = await cpf_instance.executar(
                "Gere um relatório executivo da governança dos Programas, com riscos, gaps e ações recomendadas."
            )
            resultado = {
                "relatorio": resposta.get("resposta", ""),
                "programas_total": len(PROGRAMAS),
                "timestamp": datetime.now().isoformat(),
            }
            acao = "relatorio_neo"
        else:
            resposta = await cpf_instance.executar(descricao)
            resultado = {"resposta": resposta.get("resposta", "")}
            acao = "analise_cognitiva"

        tokens = int((resultado.get("token_usage", {}) or {}).get("total_tokens", 0) if isinstance(resultado, dict) else 0)
        tempo_total_ms = int((time.perf_counter() - inicio) * 1000)

        payload = {
            **payload_base,
            "status": "sucesso",
            "acao": acao,
            "resultado": resultado,
            "tempo_total_ms": tempo_total_ms,
            "tokens_info": _token_info(tokens),
            "tokens_breakdown": _token_breakdown(tokens),
            "timestamp": datetime.now().isoformat(),
        }
        task_record = build_task_record(
            task_context=task_context,
            title=f"Missão DEM {missao_id}",
            description=descricao,
            status="completed",
            priority="media",
            current_role="executor",
            acceptance_criteria=["resultado da missão registrado"],
            evidence=[{"type": "log", "reference": f"missao:{missao_id}"}],
            summary="Missão concluída",
            status_note="completed",
            next_action="aguardar próxima missão",
        )
        _registrar_tarefa(task_record)
        await _atualizar_disc_work(task_context, "completed")
        _registrar_ultima_execucao(payload)
        await _registrar_estado_missao(missao_id, payload)
        return payload
    except Exception as exc:
        tempo_total_ms = int((time.perf_counter() - inicio) * 1000)
        erro_msg = str(exc).strip() or exc.__class__.__name__
        payload = {
            **payload_base,
            "status": "erro",
            "erro": erro_msg,
            "tempo_total_ms": tempo_total_ms,
            "tokens_info": _token_info(0),
            "tokens_breakdown": _token_breakdown(0),
            "timestamp": datetime.now().isoformat(),
        }
        task_record = build_task_record(
            task_context=task_context,
            title=f"Missão DEM {missao_id}",
            description=descricao,
            status="blocked",
            priority="media",
            current_role="executor",
            acceptance_criteria=["erro da missão registrado"],
            evidence=[{"type": "log", "reference": f"missao:{missao_id}"}],
            summary="Missão bloqueada por erro",
            status_note="blocked",
            blocker_reason=erro_msg,
            next_action="reanalisar contexto e ação",
        )
        _registrar_tarefa(task_record)
        await _atualizar_disc_work(task_context, "blocked", blockers=[erro_msg])
        _registrar_ultima_execucao(payload)
        await _registrar_estado_missao(missao_id, payload)
        return payload


@asynccontextmanager
async def lifespan(app: FastAPI):
    global dna, cpf_instance, qdrant_client, PROGRAMAS, disco_operacional, playbook_local, _tarefas_estado

    _log_moldura(
        "🤖 DEM inicializando",
        [
            "✅ Carregando DNA",
            "✅ Sincronizando Disco de propósito",
            "✅ Carregando playbook local",
            "✅ Iniciando CPF e memória",
        ],
    )
    logger.info("=============================================================")
    logger.info("🟦 NEXUS AGENT INICIALIZANDO: deus_ex_machina")
    logger.info("=============================================================")

    dna_path = Path(__file__).parent / "dna.yaml"
    with open(dna_path, "r", encoding="utf-8") as file:
        dna = yaml.safe_load(file)

    PROGRAMAS = {}
    for categoria, lista in dna.get("programas_subordinados", {}).items():
        for nome in lista:
            PROGRAMAS[nome] = {
                "categoria": categoria,
                "status": "aguardando",
                "url": None,
                "ultima_checagem": None,
            }

    disco_operacional = _carregar_yaml_com_autoheal(DISC_PATH, _default_disc())
    _tarefas_estado = _carregar_tarefas()
    playbook_local = _carregar_yaml_com_autoheal(PLAYBOOK_PATH, _default_playbook())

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
    logger.info("[system.init] ✓ Disco: Mapeado (%s)", DISC_PATH.as_posix())
    logger.info("[system.init] ✓ Qdrant: Conectado")
    logger.info("[system.init] ✓ CPF: Runtime ativo")

    _log_moldura(
        "✅ DEM pronto",
        [
            f"✅ Programas registrados: {len(PROGRAMAS)}",
            "✅ API operacional em :8114",
        ],
    )
    logger.info("=============================================================")
    logger.info("🟦 AGENTE ATIVO E VIGILANTE")
    logger.info("=============================================================")

    yield

    _log_moldura("🛑 DEM encerrando", ["✅ Encerramento limpo"])


app = FastAPI(
    title="Deus Ex Machina — Nexus Construct",
    description="Fundador 4: CEO dos Programas Agentes.",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/health")
async def health():
    return {
        "status": "vivo",
        "agente": "deus_ex_machina",
        "tipo": "cosmologia",
        "programas_sob_governanca": len(PROGRAMAS),
        "timestamp": datetime.now().isoformat(),
    }


@app.get("/disc")
async def ver_disc():
    if not disco_operacional:
        raise HTTPException(status_code=404, detail="Disco operacional indisponível.")
    return JSONResponse(disco_operacional)


@app.get("/ultima-execucao")
async def obter_ultima_execucao():
    if not ultima_execucao:
        raise HTTPException(status_code=404, detail="Nenhuma execução registrada.")
    payload = {**ultima_execucao, "task_metrics": _task_metrics()}
    return JSONResponse(payload)


@app.get("/missao/{missao_id}")
async def get_missao_detalhe(missao_id: str):
    estado = missoes_estado.get(missao_id)
    if not estado:
        raise HTTPException(status_code=404, detail=f"Missão {missao_id} não encontrada.")
    return JSONResponse(estado)


@app.get("/tarefas/{task_id}")
async def get_tarefa_detalhe(task_id: str):
    estado = _tarefas_estado.get(task_id)
    if not estado:
        raise HTTPException(status_code=404, detail=f"Tarefa {task_id} não encontrada.")
    return JSONResponse(estado)


@app.get("/tarefas")
async def listar_tarefas(limit: int = 20):
    limit = max(1, min(limit, 200))
    tarefas = list(_tarefas_estado.values())
    tarefas.sort(key=lambda item: item.get("updated_at", ""), reverse=True)
    return JSONResponse({
        "total": len(tarefas),
        "task_metrics": _task_metrics(),
        "items": tarefas[:limit],
    })


@app.post("/missao")
async def missao(req: MissaoRequest, background_tasks: BackgroundTasks):
    descricao = (req.descricao or "").strip()
    if len(descricao) < 3:
        return JSONResponse({"status": "erro", "motivo": "missao_invalida"}, status_code=400)

    missao_id = f"DM-{uuid4().hex[:8].upper()}"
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
        title=f"Missão DEM {missao_id}",
        description=descricao,
        status="in_progress",
        priority="media",
        current_role="executor",
        acceptance_criteria=["resultado da missão registrado"],
        evidence=[{"type": "log", "reference": f"missao:{missao_id}"}],
        summary="Missão iniciada",
        status_note="in_progress",
        next_action="executar pipeline de governança",
    )
    _registrar_tarefa(task_record)
    await _atualizar_disc_work(task_context, "in_progress")
    classificacao = _classificar_missao(descricao)
    pipeline = "fast-path" if classificacao["mission_class"] == "deterministica" else "governanca-cpf"

    logger.info("=============================================================")
    logger.info("🚀 INICIO DA MISSAO")
    logger.info("=============================================================")
    logger.info("[API-DEM] [TRACE] api_id=%s", missao_id)
    logger.info(
        "[API-DEM] [REQ] api_id=%s task_id=%s parent_task_id=%s classe=%s pipeline=%s prioridade=%s missao=\"%s\"",
        missao_id,
        task_context.get("task_id", "-"),
        task_context.get("parent_task_id", "-"),
        classificacao["mission_class"],
        pipeline,
        "n/a",
        " ".join((descricao or "").split())[:240],
    )
    logger.info("[MISSION.TEXT] MISSAO_INTEGRAL_BEGIN")
    for linha in descricao.splitlines() or [descricao]:
        logger.info(linha)
    logger.info("[MISSION.TEXT] MISSAO_INTEGRAL_END")

    if req.executar_async:
        background_tasks.add_task(_executar_missao, missao_id, req, task_context)
        await _registrar_estado_missao(
            missao_id,
            {
                "missao_id": missao_id,
                "descricao": descricao,
                "status": "enfileirada",
                "modo": "async",
                "timestamp": datetime.now().isoformat(),
                "task_context": task_context,
            },
        )
        logger.info(
            "[API-DEM] [DONE] api_id=%s task_id=%s parent_task_id=%s pipeline=%s tempo_ms=%s tokens=%s status=%s",
            missao_id,
            task_context.get("task_id", "-"),
            task_context.get("parent_task_id", "-"),
            pipeline,
            0,
            0,
            "enfileirada",
        )
        logger.info("=============================================================")
        logger.info("🏁 FIM DA MISSAO")
        logger.info("=============================================================")
        logger.info("[API-DEM] [TRACE] api_id=%s", missao_id)
        return JSONResponse(
            {
                "status": "enfileirada",
                "modo": "async",
                "missao_id": missao_id,
                "consulta": f"/missao/{missao_id}",
                "task_context": task_context,
            },
            status_code=202,
        )

    payload = await _executar_missao(missao_id, req, task_context)
    logger.info(
        "[API-DEM] [DONE] api_id=%s task_id=%s parent_task_id=%s pipeline=%s tempo_ms=%s tokens=%s status=%s",
        missao_id,
        task_context.get("task_id", "-"),
        task_context.get("parent_task_id", "-"),
        payload.get("pipeline", pipeline),
        payload.get("tempo_total_ms", 0),
        (payload.get("tokens_breakdown", {}) or {}).get("total_tokens", 0),
        payload.get("status", "n/a"),
    )
    logger.info("=============================================================")
    logger.info("🏁 FIM DA MISSAO")
    logger.info("=============================================================")
    logger.info("[API-DEM] [TRACE] api_id=%s", missao_id)
    return JSONResponse(payload)


@app.post("/executar-host")
async def executar_host(req: HostExecRequest):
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

    logger.info("[DEM] Comando host executado: %s", resultado.comando)
    return JSONResponse({"status": "executado", **resultado.as_dict()})


@app.get("/programas/status")
async def status_programas():
    return JSONResponse(await _coletar_status_programas_runtime())


@app.post("/programas/{programa}/missao")
async def missao_programa(programa: str, req: MissaoRequest):
    if programa not in PROGRAMAS:
        raise HTTPException(status_code=404, detail=f"Programa '{programa}' não registrado.")

    info = PROGRAMAS[programa]
    if not info.get("url"):
        raise HTTPException(status_code=503, detail=f"Programa '{programa}' sem URL registrada.")

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(f"{info['url']}/missao", json={"descricao": req.descricao})
            return JSONResponse(
                {
                    "programa": programa,
                    "missao_enviada": req.descricao,
                    "resposta_status": response.status_code,
                    "resposta": response.json() if response.status_code == 200 else None,
                }
            )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/propor-programa")
async def propor_programa(req: PropositoRequest):
    arquiteto_url = os.getenv("ARQUITETO_URL", "http://localhost:8100")
    payload = {
        "nome": req.nome,
        "proposito": req.proposito,
        "justificativa": req.justificativa,
        "solicitante": "deus_ex_machina",
        "timestamp": datetime.now().isoformat(),
    }
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(f"{arquiteto_url}/criar-agente", json=payload)
            return JSONResponse(
                {
                    "proposta_enviada": True,
                    "arquiteto_status": response.status_code,
                    "resultado": response.json() if response.status_code == 200 else None,
                }
            )
    except Exception as exc:
        logger.warning("[DEM] Arquiteto indisponível: %s", exc)
        return JSONResponse({"proposta_enviada": False, "erro": str(exc)}, status_code=503)


@app.get("/relatorio-neo")
async def relatorio_neo():
    missao = (
        "Gere um relatório executivo de governança dos Programas Agentes, "
        "destacando riscos, gaps de cobertura e recomendações operacionais."
    )
    try:
        resultado = await cpf_instance.executar(missao)
        return JSONResponse(
            {
                "relatorio": resultado.get("resposta", ""),
                "programas_registrados": len(PROGRAMAS),
                "timestamp": datetime.now().isoformat(),
            }
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/mediar-conflito")
async def mediar_conflito(req: ConflitRequest):
    missao = (
        "MEDIAÇÃO DE CONFLITO\n"
        f"Programa A: {req.programa_a}\n"
        f"Programa B: {req.programa_b}\n"
        f"Conflito: {req.descricao_conflito}\n"
        "Decida a melhor ação para estabilizar a governança."
    )
    try:
        resultado = await cpf_instance.executar(missao)
        return JSONResponse(
            {
                "mediacao": resultado.get("resposta", ""),
                "programas_envolvidos": [req.programa_a, req.programa_b],
                "timestamp": datetime.now().isoformat(),
            }
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/alerta-oraculo")
async def receber_alerta_oraculo(req: AlertaOraculoRequest):
    logger.warning(
        "[DEM] Alerta da Oráculo: %s | Agente: %s | Severidade: %s",
        req.tipo_alerta,
        req.agente,
        req.severidade,
    )

    if req.severidade in ("alto", "critico"):
        missao = (
            "ALERTA CRÍTICO DA ORÁCULO\n"
            f"Agente: {req.agente}\n"
            f"Tipo: {req.tipo_alerta}\n"
            f"Descrição: {req.descricao}\n"
            "Defina ação imediata de contenção e recuperação."
        )
        try:
            resultado = await cpf_instance.executar(missao)
            return JSONResponse(
                {
                    "alerta_recebido": True,
                    "acao_imediata": resultado.get("resposta", ""),
                    "severidade": req.severidade,
                }
            )
        except Exception as exc:
            logger.error("[DEM] Erro ao processar alerta crítico: %s", exc)

    return JSONResponse(
        {
            "alerta_recebido": True,
            "acao": "registrado_para_revisao",
            "agente": req.agente,
            "severidade": req.severidade,
        }
    )


@app.post("/registrar-programa")
async def registrar_programa(nome: str, url: str, categoria: str = "sistema"):
    PROGRAMAS[nome] = {
        "categoria": categoria,
        "status": "ativo",
        "url": url,
        "ultima_checagem": datetime.now().isoformat(),
    }
    logger.info("[DEM] Programa registrado: %s (%s) → %s", nome, categoria, url)
    return JSONResponse(
        {
            "registrado": True,
            "nome": nome,
            "categoria": categoria,
            "url": url,
            "total_programas": len(PROGRAMAS),
        }
    )


if __name__ == "__main__":
    import uvicorn

    access_log_enabled = os.getenv("NEXUS_UVICORN_ACCESS_LOG", "false").strip().lower() in {"1", "true", "yes", "on"}
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("DEM_PORT", "8114")), access_log=access_log_enabled)
