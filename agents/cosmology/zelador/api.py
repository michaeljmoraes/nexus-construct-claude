"""
Zelador — Guardião da Infraestrutura do Nexus Construct.
Porta 9002. Sem DNA Lab, sem ciclos, sem morte. É a fundação.
Monitora: Docker, Qdrant, Redis, Ollama, LiteLLM, n8n.
"""
import logging
import os
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx
import redis.asyncio as aioredis
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import JSONResponse

project_root = Path(__file__).parent.parent.parent.parent
load_dotenv(project_root / ".env")

logging.basicConfig(
    level=os.getenv("NEXUS_LOG_LEVEL", "INFO"),
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
logger = logging.getLogger("zelador.api")

# ── Configuração dos serviços monitorados ───────────────────────────────────────────────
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
AGENTES = {
    "story":           "http://localhost:8001/health",
    "arquiteto":       "http://localhost:8100/health",
    "oraculo":         "http://localhost:8101/health",
    "deus_ex_machina": "http://localhost:8114/health",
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
        return {"nome": nome, "status": "down", "erro": str(e)[:120]}


async def verificar_redis() -> dict[str, Any]:
    """Verifica conexão Redis com PING."""
    try:
        r = aioredis.Redis(host=REDIS_HOST, port=REDIS_PORT, socket_timeout=3)
        pong = await r.ping()
        await r.aclose()
        return {"nome": "redis", "status": "up" if pong else "down"}
    except Exception as e:
        return {"nome": "redis", "status": "down", "erro": str(e)[:120]}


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


# ── Endpoints ──────────────────────────────────────────────────────────────────────────────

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
    import asyncio

    tasks = [verificar_http(nome, url) for nome, url in AGENTES.items()]
    resultados = await asyncio.gather(*tasks)

    agentes = {r["nome"]: r for r in resultados}
    vivos = sum(1 for a in agentes.values() if a["status"] == "up")

    return JSONResponse({
        "agentes_vivos": vivos,
        "agentes_total": len(agentes),
        "agentes": agentes,
        "timestamp": datetime.now().isoformat(),
    })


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
    """
    Registra um novo agente no mapa de monitoramento.
    Chamado pelo Arquiteto quando cria um novo agente.
    """
    AGENTES[nome] = url + "/health"
    logger.info(f"Agente registrado: {nome} → {url}")
    return {"status": "registrado", "nome": nome, "health_url": AGENTES[nome]}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("ZELADOR_PORT", "9002")))
