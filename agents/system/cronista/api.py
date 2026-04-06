"""
Cronista — Programa de Sistema (porta 9003)
Keeper do tempo: registra e narra a história da civilização.
"""
import logging
import os
import time
from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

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
logger.setLevel(logging.INFO)
if not logger.handlers:
    _handler = logging.StreamHandler()
    _handler.setFormatter(logging.Formatter("%(asctime)s [%(name)s] %(levelname)s: %(message)s"))
    logger.addHandler(_handler)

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


class MissaoRequest(BaseModel):
    descricao: str
    prioridade: str | None = None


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
    logger.info("=============================================================")
    logger.info("🟢 cronista inicializando")
    logger.info("-------------------------------------------------------------")
    logger.info("✅ Carregando DNA")
    logger.info("✅ Sincronizando Disco de propósito")
    logger.info("✅ Carregando playbook local")
    logger.info("✅ Iniciando CPF e memória")
    logger.info("=============================================================")
    logger.info("🟦 NEXUS AGENT INICIALIZANDO: cronista")
    logger.info("=============================================================")
    try:
        DISC_DATA = await ensure_program_disc(
            name=config["name"],
            source_path=DISC_PATH,
            disc=DISC_DATA,
        )
        logger.info("[system.init] ✓ DNA Lab: Calibrado (programa)")
        logger.info("[system.init] ✓ Disco: Mapeado (%s)", DISC_PATH.as_posix())
        logger.info("[system.init] ✓ Runtime: API operacional em :%s", config.get("porta", 9003))
        logger.info("=============================================================")
        logger.info("🟦 AGENTE ATIVO E VIGILANTE")
        logger.info("=============================================================")
    except Exception as exc:
        logger.warning("[Disc] cronista bootstrap falhou: %s", exc)


@app.post("/missao")
async def missao(req: MissaoRequest):
    descricao = (req.descricao or "").strip()
    if len(descricao) < 3:
        raise HTTPException(status_code=400, detail="Missão inválida.")

    missao_id = f"CR-{uuid4().hex[:8].upper()}"
    inicio = time.perf_counter()
    pipeline = "fast-path"

    logger.info("=============================================================")
    logger.info("🚀 INICIO DA MISSAO")
    logger.info("=============================================================")
    logger.info("[API-Cronista] [TRACE] api_id=%s", missao_id)
    logger.info(
        "[API-Cronista] [REQ] api_id=%s classe=%s pipeline=%s prioridade=%s missao=\"%s\"",
        missao_id,
        "deterministica",
        pipeline,
        req.prioridade or "n/a",
        " ".join((descricao or "").split())[:240],
    )
    logger.info("[MISSION.TEXT] MISSAO_INTEGRAL_BEGIN")
    for linha in descricao.splitlines() or [descricao]:
        logger.info(linha)
    logger.info("[MISSION.TEXT] MISSAO_INTEGRAL_END")

    resposta = "Missão operacional recebida pelo cronista. Use /registrar, /historia/{agente}, /marco e /narrativa/{agente} para ações específicas."
    tempo_total_ms = int((time.perf_counter() - inicio) * 1000)

    logger.info(
        "[API-Cronista] [DONE] api_id=%s pipeline=%s tempo_ms=%s tokens=%s nas=%s cpf_id=%s",
        missao_id,
        pipeline,
        tempo_total_ms,
        0,
        "na6",
        "n/a",
    )
    logger.info("=============================================================")
    logger.info("🏁 FIM DA MISSAO")
    logger.info("=============================================================")
    logger.info("[API-Cronista] [TRACE] api_id=%s", missao_id)

    return {
        "status": "sucesso",
        "missao_id": missao_id,
        "pipeline": pipeline,
        "resposta": resposta,
        "tempo_total_ms": tempo_total_ms,
        "tokens_info": {"origem": "deterministico", "total_tokens": 0},
        "tokens_breakdown": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
        "classificacao": {"mission_class": "deterministica", "llm_required": False},
    }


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
