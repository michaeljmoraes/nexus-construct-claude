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
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Any

import io
import tarfile

import docker
import httpx
import redis.asyncio as aioredis
from dotenv import load_dotenv
from fastapi import FastAPI, BackgroundTasks
from fastapi.responses import JSONResponse
from pydantic import BaseModel

project_root = Path(__file__).parent.parent.parent.parent
load_dotenv(project_root / ".env")

logging.basicConfig(
    level=os.getenv("NEXUS_LOG_LEVEL", "INFO"),
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
logger = logging.getLogger("zelador.api")

# ── Configuração dos serviços monitorados ─────────────────────────────────────
_LITELLM_HOST = os.getenv("LITELLM_HOST", "http://localhost:4000")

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
    logger.info("🔧 Zelador inicializando — guardião da infraestrutura.")
    yield
    logger.info("Zelador desligando.")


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
    Status completo da infraestrutura — checkpoint principal do Zelador.
    Compatível com curl http://localhost:9002/health e /saude.
    """
    return await _saude_completa()


@app.get("/saude")
async def saude_alias():
    """Alias de /health para compatibilidade com a documentação."""
    return await _saude_completa()


async def _saude_completa():
    """
    Retorna o estado de saúde de TODA a infraestrutura.
    Checkpoint: todos os serviços devem aparecer como 'up'.
    """
    import asyncio

    # Verificar serviços HTTP em paralelo
    tasks = [verificar_http(nome, url) for nome, url in SERVICES.items()]
    redis_task = verificar_redis()

    resultados_http = await asyncio.gather(*tasks)
    resultado_redis = await redis_task

    servicos = {r["nome"]: r for r in resultados_http}
    servicos["redis"] = resultado_redis

    # Contar status geral
    total = len(servicos)
    up = sum(1 for s in servicos.values() if s["status"] == "up")
    tudo_ok = up == total

    return JSONResponse({
        "zelador": "vivo",
        "infraestrutura": "saudavel" if tudo_ok else "degradada",
        "servicos_up": up,
        "servicos_total": total,
        "servicos": servicos,
        "timestamp": datetime.now().isoformat(),
    })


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
    AGENTES[nome] = url + "/health"
    logger.info(f"Agente registrado: {nome} → {url}")
    return {"status": "registrado", "nome": nome, "health_url": AGENTES[nome]}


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
        env = {
            "QDRANT_HOST": "http://qdrant:6333",
            "REDIS_HOST": "redis",
            "OLLAMA_HOST": "http://host.docker.internal:11434",
            "LITELLM_URL": "http://litellm:4000",
            "OBSIDIAN_VAULT_PATH": "/vault",
            "WORLD_HTTP_URL": "http://nexus-world:8200",
        }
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
        AGENTES[req.nome] = f"http://{container_name}:{req.porta}/health"
        logger.info(f"[Zelador] Agente '{req.nome}' registrado no monitoramento.")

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
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("ZELADOR_PORT", "9002")))
