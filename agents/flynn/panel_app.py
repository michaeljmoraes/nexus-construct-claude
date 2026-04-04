"""
Delphus Oversight Interface — Painel Web de Flynn.
Serve na porta 8091. Proxeia chamadas para a API de Flynn na porta 8090.
"""
import logging
from pathlib import Path

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

logger = logging.getLogger("flynn.panel")

FLYNN_API = "http://localhost:8090"
ZELADOR_API = "http://nexus-zelador:9002"

panel_app = FastAPI(title="Delphus Oversight Interface", docs_url=None, redoc_url=None)

_static_dir = Path(__file__).parent / "static"
panel_app.mount("/static", StaticFiles(directory=str(_static_dir)), name="static")


async def _proxy(method: str, path: str, timeout: float = 30.0, **kwargs) -> dict:
    """Proxy assíncrono para a API de Flynn."""
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            r = await getattr(client, method)(f"{FLYNN_API}{path}", **kwargs)
            return r.json()
    except Exception as e:
        logger.warning(f"[Panel] Proxy error {path}: {e}")
        return {"erro": str(e)}


async def _proxy_zelador(path: str) -> dict:
    """Proxy para o Zelador."""
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.get(f"{ZELADOR_API}{path}")
            return r.json()
    except Exception as e:
        return {"erro": str(e)}


# ── Servir painel HTML ──────────────────────────────────────────────────────

@panel_app.get("/", response_class=HTMLResponse)
async def index():
    html_path = _static_dir / "panel.html"
    if html_path.exists():
        return HTMLResponse(content=html_path.read_text(encoding="utf-8"))
    return HTMLResponse("<h1>panel.html não encontrado</h1>", status_code=404)


# ── Proxy endpoints ─────────────────────────────────────────────────────────

@panel_app.get("/api/health")
async def api_health():
    return JSONResponse(await _proxy("get", "/health"))


@panel_app.get("/api/roadmap")
async def api_roadmap():
    return JSONResponse(await _proxy("get", "/roadmap"))


@panel_app.get("/api/estado")
async def api_estado():
    return JSONResponse(await _proxy("get", "/atividade/estado"))


@panel_app.get("/api/log")
async def api_log():
    return JSONResponse(await _proxy("get", "/log"))


@panel_app.get("/api/ciclo/config")
async def api_ciclo_config():
    return JSONResponse(await _proxy("get", "/ciclo/config"))


@panel_app.post("/api/missao")
async def api_missao(request: Request):
    body = await request.json()
    # Timeout longo: Flynn pode levar vários minutos processando via LLM
    return JSONResponse(await _proxy("post", "/missao", timeout=600.0, json=body))


@panel_app.post("/api/pausar")
async def api_pausar():
    return JSONResponse(await _proxy("post", "/atividade/pausar"))


@panel_app.post("/api/retomar")
async def api_retomar():
    return JSONResponse(await _proxy("post", "/atividade/retomar"))


@panel_app.put("/api/ciclo/config")
async def api_ciclo_set(request: Request):
    body = await request.json()
    return JSONResponse(await _proxy("put", "/ciclo/config", json=body))


@panel_app.get("/api/zelador/agentes")
async def api_zelador_agentes():
    return JSONResponse(await _proxy_zelador("/agentes"))


@panel_app.get("/api/zelador/health")
async def api_zelador_health():
    return JSONResponse(await _proxy_zelador("/health"))


@panel_app.get("/api/monitor/travamentos")
async def api_monitor_travamentos(
    lookback_minutes: int = 30,
    stall_minutes: int = 10,
    interval_seconds: int = 30,
):
    return JSONResponse(
        await _proxy(
            "get",
            f"/monitor/travamentos?lookback_minutes={lookback_minutes}&stall_minutes={stall_minutes}&interval_seconds={interval_seconds}",
            timeout=70.0,
        )
    )


@panel_app.get("/api/neuronios/feed")
async def api_neuronios_feed():
    return JSONResponse(await _proxy("get", "/neuronios/feed"))


@panel_app.get("/api/missao/{missao_id}")
async def api_missao_detalhe(missao_id: str):
    return JSONResponse(await _proxy("get", f"/missao/{missao_id}"))


@panel_app.post("/api/missoes/limpar")
async def api_missoes_limpar():
    return JSONResponse(await _proxy("post", "/missoes/limpar"))
