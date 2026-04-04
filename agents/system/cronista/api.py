"""
Cronista — Programa de Sistema (porta 9003)
Keeper do tempo: registra e narra a história da civilização.
"""
import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx
import yaml
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from openai import AsyncOpenAI

from shared.disc import ensure_program_disc, install_program_continuity_middleware, load_yaml_disc

if not logging.getLogger().handlers:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [cronista] %(levelname)s: %(message)s")
logger = logging.getLogger(__name__)
logger.propagate = False

CONFIG_PATH = Path(__file__).parent / "config.yaml"
config = yaml.safe_load(CONFIG_PATH.read_text())
DISC_PATH = Path(__file__).with_name("disc.yaml")
DISC_DATA: dict[str, Any] = load_yaml_disc(DISC_PATH)

app = FastAPI(title="Cronista", description=config["proposito"], version="1.0.0")
install_program_continuity_middleware(app, name=config["name"], disc=DISC_DATA, logger_obj=logger)

LITELLM_URL = os.getenv("NEXUS_LITELLM_URL", os.getenv("LITELLM_URL", "http://host.docker.internal:11434"))
LITELLM_KEY = os.getenv("LITELLM_MASTER_KEY", "")

llm = AsyncOpenAI(base_url=f"{LITELLM_URL}/v1", api_key=LITELLM_KEY)

# Histórico em memória (persistência futura: Qdrant + Obsidian)
eventos: list[dict] = []
marcos: list[dict] = []


class EventoRequest(BaseModel):
    tipo: str          # "nascimento" | "missao" | "erro_fertil" | "morte" | "upgrade" | "sinapse"
    agente: str
    descricao: str
    dados: dict = {}


class MarcoRequest(BaseModel):
    tipo: str          # "primeira_morte" | "transcendencia" | "primeiro_upgrade" | "milestone"
    descricao: str
    agentes_envolvidos: list[str] = []


@app.get("/health")
async def health():
    return {
        "status": "vivo",
        "nome": config["name"],
        "tipo": config["tipo"],
        "porta": config["porta"],
        "proposito": config["proposito"],
    }


@app.get("/disc")
async def disc():
    return DISC_DATA


@app.on_event("startup")
async def bootstrap_disc() -> None:
    global DISC_DATA
    try:
        DISC_DATA = await ensure_program_disc(
            name=config["name"],
            source_path=DISC_PATH,
            disc=DISC_DATA,
        )
    except Exception as exc:
        logger.warning("[Disc] cronista bootstrap falhou: %s", exc)


@app.get("/metricas")
async def metricas():
    return {
        "programa": "cronista",
        "eventos_registrados": len(eventos),
        "marcos_historicos": len(marcos),
        "status": "operacional",
    }


@app.post("/registrar")
async def registrar_evento(req: EventoRequest):
    """Registra evento histórico na cronologia da civilização."""
    evento = {
        "id": len(eventos) + 1,
        "timestamp": datetime.utcnow().isoformat(),
        "tipo": req.tipo,
        "agente": req.agente,
        "descricao": req.descricao,
        "dados": req.dados,
    }
    eventos.append(evento)
    logger.info(f"[{req.tipo.upper()}] {req.agente}: {req.descricao}")
    return {"registrado": True, "evento_id": evento["id"]}


@app.get("/historia/{agente}")
async def historia_agente(agente: str):
    """Timeline completa de um agente."""
    timeline = [e for e in eventos if e["agente"] == agente]
    return {
        "agente": agente,
        "total_eventos": len(timeline),
        "timeline": timeline,
    }


@app.get("/eventos/{data}")
async def eventos_por_data(data: str):
    """Todos os eventos de uma data (formato: YYYY-MM-DD)."""
    filtrados = [e for e in eventos if e["timestamp"].startswith(data)]
    return {"data": data, "eventos": filtrados, "total": len(filtrados)}


@app.get("/marcos")
async def listar_marcos():
    """Marcos históricos da civilização."""
    return {"marcos": marcos, "total": len(marcos)}


@app.post("/marco")
async def registrar_marco(req: MarcoRequest):
    """Registra marco histórico importante."""
    marco = {
        "id": len(marcos) + 1,
        "timestamp": datetime.utcnow().isoformat(),
        "tipo": req.tipo,
        "descricao": req.descricao,
        "agentes": req.agentes_envolvidos,
    }
    marcos.append(marco)
    logger.info(f"[MARCO] {req.tipo}: {req.descricao}")
    return {"registrado": True, "marco_id": marco["id"]}


@app.get("/narrativa/{agente}")
async def gerar_narrativa(agente: str):
    """Gera narrativa em linguagem natural da história de um agente."""
    timeline = [e for e in eventos if e["agente"] == agente]
    if not timeline:
        return {"agente": agente, "narrativa": f"{agente} ainda não tem história registrada."}

    resumo = "\n".join([f"- [{e['tipo']}] {e['descricao']}" for e in timeline[-20:]])
    try:
        resp = await llm.chat.completions.create(
            model="mistral-local",
            messages=[{
                "role": "user",
                "content": (
                    f"Você é o Cronista, narrador da civilização Nexus Construct.\n"
                    f"Narre em 3 parágrafos a história do agente '{agente}' com base nos eventos:\n"
                    f"{resumo}\n\nNarração épica e poética, como um cronista medieval."
                )
            }],
            max_tokens=400,
        )
        narrativa = resp.choices[0].message.content
    except Exception as e:
        narrativa = f"[LLM indisponível] {len(timeline)} eventos registrados para {agente}."

    return {"agente": agente, "narrativa": narrativa, "eventos_base": len(timeline)}


if __name__ == "__main__":
    import uvicorn
    porta = int(os.getenv("CRONISTA_PORT", config["porta"]))
    access_log_enabled = os.getenv("NEXUS_UVICORN_ACCESS_LOG", "false").strip().lower() in {"1", "true", "yes", "on"}
    uvicorn.run(app, host="0.0.0.0", port=porta, access_log=access_log_enabled)
