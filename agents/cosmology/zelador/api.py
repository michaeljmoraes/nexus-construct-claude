"""
Zelador — Guardião da Infraestrutura do Nexus Construct.
Porta 9002. Sem DNA Lab, sem ciclos, sem morte. É a fundação.
Monitora: Docker, Qdrant, Redis, Ollama, LiteLLM, n8n.
"""
import logging
import os
import re
import asyncio
import time
import json
import shlex
import subprocess
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

import io
import tarfile

import docker
import httpx
import redis.asyncio as aioredis
import yaml
from dotenv import load_dotenv
from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from shared.disc import apply_task_to_disc, build_task_context, build_task_record

project_root = Path(__file__).parent.parent.parent.parent
load_dotenv(project_root / ".env")

if not logging.getLogger().handlers:
    logging.basicConfig(
        level=os.getenv("NEXUS_LOG_LEVEL", "INFO"),
        format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    )
logger = logging.getLogger("zelador.api")
logger.propagate = False
logger.setLevel(os.getenv("NEXUS_LOG_LEVEL", "INFO"))
if not logger.handlers:
    _handler = logging.StreamHandler()
    _handler.setFormatter(logging.Formatter("%(asctime)s [%(name)s] %(levelname)s: %(message)s"))
    logger.addHandler(_handler)

DISC_PATH = Path(__file__).parent / "disc.yaml"
PLAYBOOK_PATH = Path(__file__).parent / "playbook_local.yaml"
FORCE_COGNITIVE_MODE = os.getenv("NEXUS_FORCE_COGNITIVE_MISSIONS", "true").strip().lower() in {"1", "true", "yes", "on"}

disco_operacional: dict[str, Any] = {}
playbook_local: dict[str, Any] = {}
ultima_execucao: dict[str, Any] = {}
missoes_estado: dict[str, dict[str, Any]] = {}
_tarefas_estado: dict[str, dict[str, Any]] = {}
_missao_lock = asyncio.Lock()
_TAREFAS_PATH = Path(__file__).parent / "tarefas_log.json"

# ── Configuração dos serviços monitorados ─────────────────────────────────────
_LITELLM_HOST = os.getenv("NEXUS_LITELLM_URL", os.getenv("LITELLM_URL", "http://host.docker.internal:11434"))

SERVICES = {
    "qdrant":  os.getenv("QDRANT_HOST", "http://localhost:6333") + "/health",
    "litellm": _LITELLM_HOST + "/health/liveliness",
    "ollama":  os.getenv("OLLAMA_HOST", "http://localhost:11434") + "/api/tags",
    "n8n":     os.getenv("N8N_HOST",    "http://localhost:5678") + "/healthz",
}

SERVICE_HEADERS: dict[str, dict] = {}

REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))

# Agentes conhecidos para verificar se estão vivos
# IMPORTANTE: usar hostnames Docker (não localhost) — containers comunicam pela nexus-network
AGENTES = {
    "story":           "http://nexus-story:8001/health",
    "arquiteto":       "http://nexus-arquiteto:8100/health",
    "oraculo":         "http://nexus-oraculo:8101/health",
    "deus_ex_machina": "http://nexus-dem:8114/health",
    "flynn":           "http://nexus-flynn:8090/health",
}

AGENTES_CACHE_TTL = float(os.getenv("ZELADOR_AGENTES_CACHE_TTL", "5"))
_agentes_cache: dict[str, Any] | None = None
_agentes_cache_ts: float = 0.0
_agentes_cache_lock = asyncio.Lock()


def _normalizar_health_url(url: str) -> str:
    base = (url or "").strip().rstrip("/")
    return base if base.endswith("/health") else f"{base}/health"


def _registrar_agente_monitoramento(nome: str, url: str) -> tuple[bool, str]:
    health_url = _normalizar_health_url(url)
    existente = AGENTES.get(nome)
    if existente == health_url:
        return False, health_url
    AGENTES[nome] = health_url
    return True, health_url


def _log_moldura(etapa: str, itens: list[str]) -> None:
    logger.info("┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓")
    logger.info(f"┃ {etapa}")
    for item in itens:
        logger.info(f"┃ {item}")
    logger.info("┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛")


def _default_disc() -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        "agente": "zelador",
        "classe": "founder",
        "dominio": "infra",
        "identidade": {
            "essencia": "Guardião de infraestrutura e execução operacional controlada.",
            "tom": "Objetivo, direto e verificável.",
        },
        "missao_primaria": {
            "descricao": "Manter infraestrutura viva, diagnosticar saúde e implantar agentes.",
            "responsabilidades": [
                "diagnostico_infra",
                "status_agentes",
                "implantar_agente",
                "execucao_host_controlada",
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
                "keywords": [
                    "health",
                    "saude",
                    "status",
                    "infra",
                    "container",
                    "servico",
                    "agentes",
                    "host",
                    "comando",
                ],
                "pipeline": "fast-path",
            },
            "cognitiva": {
                "keywords": ["estrategia", "analisar", "prever", "otimizar"],
                "pipeline": "analise-controlada",
            },
            "ambigua": {
                "keywords": [],
                "pipeline": "analise-controlada",
            },
        },
    }


def _carregar_yaml_com_autoheal(path: Path, fallback: dict[str, Any]) -> dict[str, Any]:
    if not path.exists():
        path.write_text(yaml.safe_dump(fallback, allow_unicode=True, sort_keys=False), encoding="utf-8")
        return dict(fallback)
    try:
        loaded = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        if not isinstance(loaded, dict):
            raise ValueError("YAML inválido")
        return loaded
    except Exception as exc:
        logger.warning(f"[api] Auto-heal ativado para {path.name}: {exc}")
        path.write_text(yaml.safe_dump(fallback, allow_unicode=True, sort_keys=False), encoding="utf-8")
        return dict(fallback)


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

    deterministica = ["health", "saude", "status", "infra", "container", "servico", "agentes", "host", "comando"]
    cognitiva = ["estrategia", "analisar", "prever", "otimizar"]

    if any(token in texto for token in deterministica):
        return {
            "mission_class": "deterministica",
            "llm_required": False,
            "confidence": 0.94,
            "reason_codes": ["keyword_operacional"],
        }
    if any(token in texto for token in cognitiva):
        return {
            "mission_class": "cognitiva",
            "llm_required": False,
            "confidence": 0.78,
            "reason_codes": ["keyword_cognitiva"],
        }
    return {
        "mission_class": "ambigua",
        "llm_required": True,
        "confidence": 0.5,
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


def _token_info(tokens: int) -> dict[str, Any]:
    return {
        "tokens_total": int(tokens or 0),
        "origem": "execucao_operacional_local",
        "custo_estimado_usd": 0.0,
        "observacao": "Telemetria operacional sem custo financeiro direto.",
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
        logger.warning("[Zelador] Falha ao persistir tarefas: %s", exc)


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


def _registrar_ultima_execucao(payload: dict[str, Any]) -> None:
    global ultima_execucao
    ultima_execucao = {
        **payload,
        "registrado_em": datetime.now().isoformat(),
    }


async def _registrar_estado_missao(missao_id: str, payload: dict[str, Any]) -> None:
    async with _missao_lock:
        missoes_estado[missao_id] = payload


def _host_exec_enabled() -> bool:
    return os.getenv("ZELADOR_HOST_EXEC_ENABLED", "false").strip().lower() in {"1", "true", "yes", "on"}


def _parse_csv_env(nome: str, padrao: str) -> list[str]:
    bruto = os.getenv(nome, padrao)
    return [item.strip().lower() for item in bruto.split(",") if item.strip()]


def _validar_comando_host(args: list[str]) -> None:
    if not args:
        raise ValueError("Comando vazio.")

    allowlist_default = (
        "python,python3,pip,pip3,git,gh,docker,docker-compose,docker.exe,"
        "powershell,pwsh,curl,whoami,ipconfig,ping"
    )
    blocked_default = (
        "rm -rf,del /f /s /q,format,cipher /w,shutdown,reboot,poweroff,"
        "mkfs,dd if=,> /dev/, :(){:|:&};:,curl | bash,wget | sh"
    )

    allowlist = _parse_csv_env("ZELADOR_HOST_EXEC_ALLOWLIST", allowlist_default)
    command = Path(args[0]).name.lower()
    if allowlist and "*" not in allowlist and command not in allowlist:
        raise ValueError(f"Comando não permitido pela allowlist: {command}")

    joined = " ".join(args).lower()
    blocked_patterns = _parse_csv_env("ZELADOR_HOST_EXEC_BLOCK_PATTERNS", blocked_default)
    for pattern in blocked_patterns:
        if pattern and pattern in joined:
            raise ValueError(f"Comando bloqueado por política de segurança: {pattern}")


def _normalizar_comando(comando: str | list[str]) -> list[str]:
    if isinstance(comando, list):
        if not comando:
            raise ValueError("Comando vazio.")
        return [str(item) for item in comando]
    texto = (comando or "").strip()
    if not texto:
        raise ValueError("Comando vazio.")
    return shlex.split(texto, posix=os.name != "nt")


def _executar_comando_host(comando: str | list[str], cwd: str | None = None, timeout_seconds: int = 30) -> dict[str, Any]:
    if not _host_exec_enabled():
        raise PermissionError("Execução de comandos no host desabilitada por configuração.")

    args = _normalizar_comando(comando)
    _validar_comando_host(args)
    inicio = time.perf_counter()
    processo = subprocess.run(
        args,
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=timeout_seconds,
        shell=False,
        check=False,
    )
    duracao = round(time.perf_counter() - inicio, 3)
    return {
        "comando": args,
        "exit_code": processo.returncode,
        "stdout": processo.stdout or "",
        "stderr": processo.stderr or "",
        "duration_seconds": duracao,
    }


async def verificar_http(nome: str, url: str, timeout: float = 3.0) -> dict[str, Any]:
    """Faz GET no url e retorna status. Usa headers extras se configurados."""
    headers = SERVICE_HEADERS.get(nome, {})
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            r = await client.get(url, headers=headers)
            ok = r.status_code < 500
            return {"nome": nome, "status": "up" if ok else "down", "http_code": r.status_code}
    except Exception as e:
        return {"nome": nome, "status": "down", "erro": str(e)}


async def verificar_redis() -> dict[str, Any]:
    """Verifica conexão Redis com PING. Garante fechamento da conexão em qualquer caso."""
    r = None
    import re
    try:
        r = aioredis.Redis(host=REDIS_HOST, port=REDIS_PORT, socket_timeout=3)
        pong = await r.ping()
        return {"nome": "redis", "status": "up" if pong else "down"}
    except Exception as e:
        return {"nome": "redis", "status": "down", "erro": str(e)}
    finally:
        if r is not None:
            try:
                await r.aclose()
            except Exception:
                pass


@asynccontextmanager
async def lifespan(app: FastAPI):
    global disco_operacional, playbook_local, _tarefas_estado
    _log_moldura(
        "🔧 Zelador inicializando",
        [
            "✅ Carregando Disco de propósito",
            "✅ Carregando playbook local",
            "✅ Armando monitoramento de serviços",
            "✅ API operacional em :9002",
        ],
    )
    logger.info("=============================================================")
    logger.info("🟦 NEXUS AGENT INICIALIZANDO: zelador")
    logger.info("=============================================================")
    disco_operacional = _carregar_yaml_com_autoheal(DISC_PATH, _default_disc())
    _tarefas_estado = _carregar_tarefas()
    playbook_local = _carregar_yaml_com_autoheal(PLAYBOOK_PATH, _default_playbook())
    logger.info("[system.init] ✓ Disco: Mapeado (%s)", DISC_PATH.as_posix())
    logger.info("[system.init] ✓ Playbook: Carregado (%s)", PLAYBOOK_PATH.as_posix())
    logger.info("[system.init] ✓ Runtime: Monitoramento ativo")
    logger.info("=============================================================")
    logger.info("🟦 AGENTE ATIVO E VIGILANTE")
    logger.info("=============================================================")
    yield
    _log_moldura("🛑 Zelador encerrando", ["✅ Encerramento limpo"])


app = FastAPI(
    title="Zelador — Nexus Construct",
    description="Guardião da infraestrutura. Monitora todos os serviços do ecossistema.",
    version="1.0.0",
    lifespan=lifespan,
)


# ── Endpoints ─────────────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    """
    Status completo da infraestrutura — checkpoint principal do Zelador/Caretaker.
    Endpoint canônico: /health.
    """
    return await _saude_completa()


async def _saude_completa():
    """
    Retorna o estado de saúde de TODA a infraestrutura.
    Checkpoint: todos os serviços devem aparecer como 'up'.
    """
    return JSONResponse(await _coletar_saude_payload())


async def _coletar_saude_payload() -> dict[str, Any]:
    """Coleta payload de saúde consolidado dos serviços monitorados."""
    tasks = [verificar_http(nome, url) for nome, url in SERVICES.items()]
    redis_task = verificar_redis()

    resultados_http = await asyncio.gather(*tasks)
    resultado_redis = await redis_task

    servicos = {r["nome"]: r for r in resultados_http}
    servicos["redis"] = resultado_redis

    optional_raw = os.getenv("ZELADOR_OPTIONAL_SERVICES", "litellm")
    optional_services = {item.strip().lower() for item in optional_raw.split(",") if item.strip()}

    total = len(servicos)
    up = sum(1 for s in servicos.values() if s["status"] == "up")

    required = {
        nome: info
        for nome, info in servicos.items()
        if nome.lower() not in optional_services
    }
    required_total = len(required)
    required_up = sum(1 for s in required.values() if s["status"] == "up")
    tudo_ok = required_up == required_total if required_total > 0 else True

    return {
        "zelador": "vivo",
        "infraestrutura": "saudavel" if tudo_ok else "degradada",
        "servicos_up": up,
        "servicos_total": total,
        "servicos_obrigatorios_up": required_up,
        "servicos_obrigatorios_total": required_total,
        "servicos_opcionais": sorted(optional_services),
        "servicos": servicos,
        "timestamp": datetime.now().isoformat(),
    }


@app.get("/agentes")
async def status_agentes():
    """Verifica quais agentes da civilização estão respondendo."""
    global _agentes_cache, _agentes_cache_ts

    agora = time.monotonic()
    if _agentes_cache and (agora - _agentes_cache_ts) < AGENTES_CACHE_TTL:
        return JSONResponse(_agentes_cache)

    async with _agentes_cache_lock:
        agora = time.monotonic()
        if _agentes_cache and (agora - _agentes_cache_ts) < AGENTES_CACHE_TTL:
            return JSONResponse(_agentes_cache)

        tasks = [verificar_http(nome, url) for nome, url in AGENTES.items()]
        resultados = await asyncio.gather(*tasks)

        agentes = {r["nome"]: r for r in resultados}
        vivos = sum(1 for a in agentes.values() if a["status"] == "up")

        payload = {
            "agentes_vivos": vivos,
            "agentes_total": len(agentes),
            "agentes": agentes,
            "timestamp": datetime.now().isoformat(),
            "cache_ttl_seconds": AGENTES_CACHE_TTL,
        }
        _agentes_cache = payload
        _agentes_cache_ts = time.monotonic()

    return JSONResponse(payload)


@app.get("/servico/{nome}")
async def verificar_servico(nome: str):
    """Verifica um serviço específico pelo nome (qdrant, redis, litellm, ollama, n8n)."""
    if nome == "redis":
        return await verificar_redis()
    if nome in SERVICES:
        return await verificar_http(nome, SERVICES[nome])
    if nome in AGENTES:
        return await verificar_http(nome, AGENTES[nome])
    return JSONResponse(
        {"erro": f"Serviço '{nome}' desconhecido. Opções: {list(SERVICES) + ['redis'] + list(AGENTES)}"},
        status_code=404,
    )


@app.post("/registrar-agente")
async def registrar_agente(nome: str, url: str):
    """Registra um novo agente no mapa de monitoramento."""
    atualizado, health_url = _registrar_agente_monitoramento(nome, url)
    if atualizado:
        logger.info(f"Agente registrado: {nome} → {health_url}")
        status = "registrado"
    else:
        logger.debug(f"Agente já estava registrado: {nome} → {health_url}")
        status = "ja_registrado"
    return {"status": status, "nome": nome, "health_url": health_url}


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
    owned_by: str = "zelador"


class HostExecRequest(BaseModel):
    comando: str | list[str]
    cwd: str | None = None
    timeout_seconds: int = 30


@app.get("/disc")
async def ver_disco():
    """Retorna o Disco de propósito operacional do Zelador."""
    if not disco_operacional:
        raise HTTPException(status_code=404, detail="Disco de propósito indisponível.")
    return JSONResponse(disco_operacional)


@app.get("/ultima-execucao")
async def obter_ultima_execucao():
    """Retorna auditoria compacta da última execução."""
    if not ultima_execucao:
        raise HTTPException(status_code=404, detail="Nenhuma execução registrada.")
    payload = {**ultima_execucao, "task_metrics": _task_metrics()}
    return JSONResponse(payload)


@app.get("/missao/{missao_id}")
async def get_missao_detalhe(missao_id: str):
    """Consulta estado detalhado de uma missão do Zelador."""
    estado = missoes_estado.get(missao_id)
    if not estado:
        raise HTTPException(status_code=404, detail=f"Missão {missao_id} não encontrada.")
    return JSONResponse(estado)


@app.get("/tarefas/{task_id}")
async def get_tarefa_detalhe(task_id: str):
    """Consulta estado detalhado de uma tarefa do Zelador."""
    estado = _tarefas_estado.get(task_id)
    if not estado:
        raise HTTPException(status_code=404, detail=f"Tarefa {task_id} não encontrada.")
    return JSONResponse(estado)


@app.get("/tarefas")
async def listar_tarefas(limit: int = 20):
    """Lista tarefas recentes para auditoria operacional."""
    limit = max(1, min(limit, 200))
    tarefas = list(_tarefas_estado.values())
    tarefas.sort(key=lambda item: item.get("updated_at", ""), reverse=True)
    return JSONResponse(
        {
            "total": len(tarefas),
            "task_metrics": _task_metrics(),
            "items": tarefas[:limit],
        }
    )


async def _executar_missao(missao_id: str, req: MissaoRequest, task_context: dict[str, Any]) -> dict[str, Any]:
    descricao = (req.descricao or "").strip()
    inicio = time.perf_counter()
    classificacao = _classificar_missao(descricao)
    workflow_candidates = _workflow_candidates(descricao)

    pipeline = "fast-path" if classificacao["mission_class"] == "deterministica" else "analise-controlada"
    texto = descricao.lower()

    payload_base: dict[str, Any] = {
        "missao_id": missao_id,
        "descricao": descricao,
        "pipeline": pipeline,
        "classificacao": classificacao,
        "workflow_candidates": workflow_candidates,
    }

    await _registrar_estado_missao(missao_id, {**payload_base, "status": "progress", "timestamp": datetime.now().isoformat()})

    try:
        acao = "diagnostico_infra"
        resultado: Any

        if req.comando is not None and ("host" in texto or "comando" in texto):
            acao = "executar_host"
            resultado = await asyncio.to_thread(
                _executar_comando_host,
                req.comando,
                req.cwd,
                int(req.timeout_seconds or 30),
            )
        elif any(token in texto for token in ("health", "saude", "status", "infra", "container", "servico", "serviço")):
            acao = "diagnostico_infra"
            resultado = await _coletar_saude_payload()
        elif "agentes" in texto:
            acao = "status_agentes"
            tasks = [verificar_http(nome, url) for nome, url in AGENTES.items()]
            resultados = await asyncio.gather(*tasks)
            agentes = {r["nome"]: r for r in resultados}
            vivos = sum(1 for a in agentes.values() if a["status"] == "up")
            resultado = {
                "agentes_vivos": vivos,
                "agentes_total": len(agentes),
                "agentes": agentes,
                "timestamp": datetime.now().isoformat(),
            }
        else:
            acao = "nao_suportado"
            resultado = {
                "mensagem": "Missão recebida, mas não há ação operacional mapeada no Zelador para este texto.",
                "acoes_suportadas": [
                    "diagnostico_infra",
                    "status_agentes",
                    "executar_host (requer ZELADOR_HOST_EXEC_ENABLED=true)",
                    "implantar-agente",
                ],
            }

        tempo_total_ms = int((time.perf_counter() - inicio) * 1000)
        payload = {
            **payload_base,
            "status": "sucesso" if acao != "nao_suportado" else "nao_suportado",
            "acao": acao,
            "resultado": resultado,
            "tempo_total_ms": tempo_total_ms,
            "tokens_info": _token_info(0),
            "tokens_breakdown": _token_breakdown(0),
            "timestamp": datetime.now().isoformat(),
            "task_context": task_context,
        }
        task_record = build_task_record(
            task_context=task_context,
            title=f"Missão Zelador {missao_id}",
            description=descricao,
            status="completed" if acao != "nao_suportado" else "canceled",
            priority="media",
            current_role="executor",
            acceptance_criteria=["resultado operacional registrado"],
            evidence=[{"type": "log", "reference": f"missao:{missao_id}"}],
            summary="Missão processada",
            status_note=payload["status"],
            next_action="aguardar próxima missão",
        )
        _registrar_tarefa(task_record)
        await _atualizar_disc_work(task_context, "completed" if acao != "nao_suportado" else "idle")
        await _registrar_estado_missao(missao_id, payload)
        _registrar_ultima_execucao(payload)
        return payload
    except Exception as exc:
        tempo_total_ms = int((time.perf_counter() - inicio) * 1000)
        erro_payload = {
            **payload_base,
            "status": "erro",
            "erro": str(exc),
            "tempo_total_ms": tempo_total_ms,
            "timestamp": datetime.now().isoformat(),
            "tokens_info": _token_info(0),
            "tokens_breakdown": _token_breakdown(0),
            "task_context": task_context,
        }
        task_record = build_task_record(
            task_context=task_context,
            title=f"Missão Zelador {missao_id}",
            description=descricao,
            status="blocked",
            priority="media",
            current_role="executor",
            acceptance_criteria=["erro registrado e reportado"],
            evidence=[{"type": "log", "reference": f"missao:{missao_id}"}],
            summary="Missão bloqueada por erro",
            status_note="blocked",
            blocker_reason=str(exc),
            next_action="reanalisar comando e dependências",
        )
        _registrar_tarefa(task_record)
        await _atualizar_disc_work(task_context, "blocked", blockers=[str(exc)])
        await _registrar_estado_missao(missao_id, erro_payload)
        _registrar_ultima_execucao(erro_payload)
        return erro_payload


@app.post("/missao")
async def receber_missao(req: MissaoRequest, background_tasks: BackgroundTasks):
    """Contrato canônico de delegação para o Zelador via Flynn, com modo sync/async."""
    descricao = (req.descricao or "").strip()
    if len(descricao) < 3:
        return JSONResponse({"status": "erro", "motivo": "missao_invalida"}, status_code=400)

    missao_id = f"ZL-{uuid4().hex[:8].upper()}"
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
        title=f"Missão Zelador {missao_id}",
        description=descricao,
        status="in_progress",
        priority="media",
        current_role="executor",
        acceptance_criteria=["resultado operacional registrado"],
        evidence=[{"type": "log", "reference": f"missao:{missao_id}"}],
        summary="Missão iniciada",
        status_note="in_progress",
        next_action="executar rotina operacional",
    )
    _registrar_tarefa(task_record)
    await _atualizar_disc_work(task_context, "in_progress")
    classificacao = _classificar_missao(descricao)
    pipeline = "fast-path" if classificacao["mission_class"] == "deterministica" else "analise-controlada"

    logger.info("=============================================================")
    logger.info("🚀 INICIO DA MISSAO")
    logger.info("=============================================================")
    logger.info("[API-Zelador] [TRACE] api_id=%s", missao_id)
    logger.info(
        "[API-Zelador] [REQ] api_id=%s task_id=%s parent_task_id=%s classe=%s pipeline=%s prioridade=%s missao=\"%s\"",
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
            "[API-Zelador] [DONE] api_id=%s task_id=%s parent_task_id=%s pipeline=%s tempo_ms=%s tokens=%s status=%s",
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
        logger.info("[API-Zelador] [TRACE] api_id=%s", missao_id)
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
        "[API-Zelador] [DONE] api_id=%s task_id=%s parent_task_id=%s pipeline=%s tempo_ms=%s tokens=%s status=%s",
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
    logger.info("[API-Zelador] [TRACE] api_id=%s", missao_id)
    return JSONResponse(payload)


@app.post("/executar-host")
async def executar_host(req: HostExecRequest):
    """Executa comando no host de forma controlada, sujeito ao flag de segurança."""
    try:
        resultado = await asyncio.to_thread(
            _executar_comando_host,
            req.comando,
            req.cwd,
            int(req.timeout_seconds or 30),
        )
        return JSONResponse({"status": "executado", **resultado})
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


# ── Models para implantação ────────────────────────────────────────────────────

class ImplantarAgenteRequest(BaseModel):
    nome: str
    tipo: str = "pessoa"
    porta: int = 8200
    env_extras: dict = {}


# ── Implantação de agentes via Docker SDK ──────────────────────────────────────

@app.post("/implantar-agente")
async def implantar_agente(req: ImplantarAgenteRequest, background_tasks: BackgroundTasks):
    """
    Zelador builda e sobe um container para um novo agente.
    Chamado pelo Arquiteto após gerar os arquivos do agente.
    Usa Docker SDK via socket montado: /var/run/docker.sock
    """
    logger.info(f"[Zelador] Iniciando implantação: {req.nome} (tipo={req.tipo}, porta={req.porta})")
    background_tasks.add_task(_implantar_background, req)
    return JSONResponse({
        "status": "implantando",
        "agente": req.nome,
        "porta": req.porta,
        "mensagem": f"Build + deploy de '{req.nome}' iniciado em background.",
    })


async def _implantar_background(req: ImplantarAgenteRequest) -> None:
    """Executa build e run do container em background."""
    import asyncio
    loop = asyncio.get_event_loop()
    await loop.run_in_executor(None, _build_e_run, req)


def _build_e_run(req: ImplantarAgenteRequest) -> None:
    """
    Builda imagem e sobe container usando Docker Python SDK.
    O contexto do build é enviado como tarfile (sem depender de path do host).
    """
    candidates = [
        Path("/agents"),
        Path("/app/agents"),
        Path(__file__).parent.parent.parent / "agents",
    ]
    agents_dir = next((path for path in candidates if path.exists()), candidates[-1])

    # Determinar diretório do agente
    if req.tipo == "cosmologia":
        agent_dir = agents_dir / "cosmology" / req.nome
    elif req.tipo == "programa":
        agent_dir = agents_dir / "programas" / req.nome
    else:
        agent_dir = agents_dir / req.nome

    shared_candidates = [
        Path("/app/shared"),
        Path("/shared"),
        Path(__file__).parent.parent.parent / "shared",
    ]
    shared_dir = next((path for path in shared_candidates if path.exists()), shared_candidates[-1])

    if not agent_dir.exists():
        logger.error(f"[Zelador] Diretório do agente não encontrado: {agent_dir}")
        return

    dockerfile_path = agent_dir / "Dockerfile"
    if not dockerfile_path.exists():
        logger.error(f"[Zelador] Dockerfile não encontrado: {dockerfile_path}")
        return

    normalized_name = re.sub(r"[^a-z0-9_.-]+", "-", req.nome.lower()).strip("-") or "agente"
    image_name = f"nexus-{normalized_name}"
    if req.tipo == "cosmologia":
        prefix = "founder"
    elif req.tipo == "programa":
        prefix = "program"
    else:
        prefix = "person"
    container_name = f"{prefix}-{normalized_name}"
    network_name = "nexus-network"

    try:
        client = docker.from_env()

        # Montar contexto como tarfile em memória
        logger.info(f"[Zelador] Montando contexto de build para '{req.nome}'...")
        tar_buf = io.BytesIO()
        with tarfile.open(fileobj=tar_buf, mode="w:gz") as tar:
            # Arquivos do agente (na raiz do contexto)
            for f in agent_dir.rglob("*"):
                if f.is_file() and "__pycache__" not in str(f):
                    arcname = f.relative_to(agent_dir)
                    tar.add(str(f), arcname=str(arcname))

            # Diretório shared/
            if shared_dir.exists():
                for f in shared_dir.rglob("*"):
                    if f.is_file() and "__pycache__" not in str(f):
                        arcname = Path("shared") / f.relative_to(shared_dir)
                        tar.add(str(f), arcname=str(arcname))

        tar_buf.seek(0)

        # Build da imagem
        logger.info(f"[Zelador] Buildando imagem '{image_name}'...")
        image, build_logs = client.images.build(
            fileobj=tar_buf,
            custom_context=True,
            tag=image_name,
            rm=True,
        )
        for log in build_logs:
            if "stream" in log and log["stream"].strip():
                logger.debug(f"[Zelador] Build: {log['stream'].strip()}")

        logger.info(f"[Zelador] ✓ Imagem '{image_name}' buildada.")

        # Remover container anterior se existir
        try:
            old = client.containers.get(container_name)
            old.stop(timeout=5)
            old.remove()
            logger.info(f"[Zelador] Container anterior '{container_name}' removido.")
        except docker.errors.NotFound:
            pass

        # Variáveis de ambiente
        unified_litellm_url = os.getenv("NEXUS_LITELLM_URL", os.getenv("LITELLM_URL", "http://host.docker.internal:11434"))
        langfuse_host = os.getenv("LANGFUSE_HOST", "http://nexus-langfuse:3000")
        langfuse_public_key = os.getenv("LANGFUSE_PUBLIC_KEY", "")
        langfuse_secret_key = os.getenv("LANGFUSE_SECRET_KEY", "")
        env = {
            "QDRANT_HOST": "http://qdrant:6333",
            "REDIS_HOST": "redis",
            "OLLAMA_HOST": "http://host.docker.internal:11434",
            "LITELLM_URL": unified_litellm_url,
            "OBSIDIAN_VAULT_PATH": "/vault",
            "WORLD_HTTP_URL": "http://nexus-world:8200",
            "LANGFUSE_HOST": langfuse_host,
        }
        if langfuse_public_key:
            env["LANGFUSE_PUBLIC_KEY"] = langfuse_public_key
        if langfuse_secret_key:
            env["LANGFUSE_SECRET_KEY"] = langfuse_secret_key

        # Optional tracing metadata for better filtering in Langfuse UI.
        if os.getenv("LANGFUSE_ENV"):
            env["LANGFUSE_ENV"] = os.getenv("LANGFUSE_ENV", "")
        if os.getenv("LANGFUSE_RELEASE"):
            env["LANGFUSE_RELEASE"] = os.getenv("LANGFUSE_RELEASE", "")

        env.update(req.env_extras)

        # Iniciar container
        logger.info(f"[Zelador] Iniciando container '{container_name}' na porta {req.porta}...")
        container = client.containers.run(
            image_name,
            name=container_name,
            detach=True,
            ports={f"{req.porta}/tcp": req.porta},
            network=network_name,
            environment=env,
            labels={
                "com.docker.compose.project": "nexus-onboarding",
                "com.docker.compose.service": normalized_name,
                "nexus.onboarding": "true",
            },
            restart_policy={"Name": "unless-stopped"},
        )

        logger.info(f"[Zelador] ✅ Agente '{req.nome}' implantado! Container: {container.short_id} Porta: {req.porta}")

        # Registrar no mapa de monitoramento
        atualizado, _ = _registrar_agente_monitoramento(req.nome, f"http://{container_name}:{req.porta}")
        if atualizado:
            logger.info(f"[Zelador] Agente '{req.nome}' registrado no monitoramento.")
        else:
            logger.debug(f"[Zelador] Agente '{req.nome}' já estava registrado no monitoramento.")

        _atualizar_compose_onboarding(
            req=req,
            normalized_name=normalized_name,
            image_name=image_name,
            container_name=container_name,
            env=env,
            network_name=network_name,
        )

    except Exception as e:
        logger.error(f"[Zelador] ❌ Erro ao implantar '{req.nome}': {e}", exc_info=True)


def _atualizar_compose_onboarding(
    req: ImplantarAgenteRequest,
    normalized_name: str,
    image_name: str,
    container_name: str,
    env: dict[str, str],
    network_name: str,
) -> None:
    """Cria/atualiza o compose de onboarding com serviços dos agentes de teste."""
    infra_dir = _resolver_infra_dir()
    infra_dir.mkdir(parents=True, exist_ok=True)

    registry_path = infra_dir / "onboarding_registry.json"
    compose_path = infra_dir / "docker-compose-onboarding.yml"

    registry: dict[str, Any] = {}
    if registry_path.exists():
        try:
            registry = json.loads(registry_path.read_text(encoding="utf-8"))
        except Exception:
            registry = {}

    if req.tipo == "cosmologia":
        agent_class = "founder"
    elif req.tipo == "programa":
        agent_class = "program"
    else:
        agent_class = "person"

    registry[normalized_name] = {
        "service_name": normalized_name,
        "image": image_name,
        "container_name": container_name,
        "porta": req.porta,
        "tipo": agent_class,
        "environment": env,
        "network": network_name,
    }

    registry_path.write_text(json.dumps(registry, indent=2, ensure_ascii=False), encoding="utf-8")
    compose_path.write_text(_render_compose_onboarding(registry, network_name), encoding="utf-8")
    logger.info(f"[Zelador] Compose Onboarding atualizado: {compose_path}")


def _resolver_infra_dir() -> Path:
    """Resolve diretório infra no container/host para persistir compose de onboarding."""
    candidates = [
        Path("/app/infra"),
        project_root / "infra",
        Path(__file__).parent.parent.parent.parent / "infra",
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return candidates[0]


def _render_compose_onboarding(registry: dict[str, Any], network_name: str) -> str:
    """Renderiza arquivo docker-compose do onboarding a partir do registry."""
    lines: list[str] = [
        "name: nexus-onboarding",
        "",
        "services:",
    ]

    for service_name in sorted(registry.keys()):
        item = registry[service_name]
        raw_tipo = str(item.get("tipo", "person")).lower().strip()
        if raw_tipo in {"pessoa", "person"}:
            agent_class = "person"
        elif raw_tipo in {"cosmologia", "founder"}:
            agent_class = "founder"
        elif raw_tipo in {"programa", "program"}:
            agent_class = "program"
        else:
            agent_class = "person"
        lines.extend([
            f"  {service_name}:",
            f"    image: {item['image']}",
            f"    container_name: {item['container_name']}",
            "    labels:",
            "      - nexus.kind=agent",
            "      - nexus.domain=onboarding",
            f"      - nexus.agent_class={agent_class}",
            f"      - nexus.agent_name={service_name}",
            "      - nexus.operator=delphus",
            "    ports:",
            f"      - \"{item['porta']}:{item['porta']}\"",
            "    environment:",
        ])

        environment = item.get("environment", {})
        for key in sorted(environment.keys()):
            value = str(environment[key])
            lines.append(f"      - {key}={value}")

        lines.extend([
            "    restart: unless-stopped",
            "    networks:",
            f"      {network_name}:",
            "        aliases:",
            f"          - {item['container_name']}",
            "",
        ])

    lines.extend([
        "networks:",
        f"  {network_name}:",
        "    external: true",
        f"    name: {network_name}",
        "",
    ])

    return "\n".join(lines)


if __name__ == "__main__":
    import uvicorn
    access_log_enabled = os.getenv("NEXUS_UVICORN_ACCESS_LOG", "false").strip().lower() in {"1", "true", "yes", "on"}
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("ZELADOR_PORT", "9002")), access_log=access_log_enabled)
