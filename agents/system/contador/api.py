"""
Contador — Programa de Sistema (porta 9001)
Monitor financeiro: custos, ciclos e ROI de todos os agentes.
"""
import logging
import os
import asyncio
import time
from pathlib import Path
from typing import Any, Optional
from uuid import uuid4

import httpx
import yaml
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from shared.disc import ensure_program_disc, install_program_continuity_middleware, load_yaml_disc

if not logging.getLogger().handlers:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [contador] %(levelname)s: %(message)s")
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

app = FastAPI(title="Contador", description=config["proposito"], version="1.0.0")
install_program_continuity_middleware(app, name=config["name"], disc=DISC_DATA, logger_obj=logger)

LITELLM_URL = os.getenv("NEXUS_LITELLM_URL", os.getenv("LITELLM_URL", "http://host.docker.internal:11434"))
ZELADOR_URL = os.getenv("ZELADOR_URL", "http://zelador:9002")
LANGFUSE_URL = os.getenv("LANGFUSE_URL", "http://langfuse:3000")

# Registro de alertas em memória (persistência futura: Qdrant/Obsidian)
alertas: list[dict] = []


class AlertaRequest(BaseModel):
    agente: str
    tipo: str  # "custo" | "ciclos" | "roi"
    threshold: float
    valor_atual: float
    mensagem: str


class MissaoRequest(BaseModel):
    descricao: Optional[str] = None
    missao: Optional[str] = None
    prioridade: Optional[str] = None

    def texto_missao(self) -> str:
        return (self.descricao or self.missao or "").strip()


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
    logger.info("🟢 contador inicializando")
    logger.info("-------------------------------------------------------------")
    logger.info("✅ Carregando DNA")
    logger.info("✅ Sincronizando Disco de propósito")
    logger.info("✅ Carregando playbook local")
    logger.info("✅ Iniciando CPF e memória")
    logger.info("=============================================================")
    logger.info("🟦 NEXUS AGENT INICIALIZANDO: contador")
    logger.info("=============================================================")
    try:
        DISC_DATA = await ensure_program_disc(
            name=config["name"],
            source_path=DISC_PATH,
            disc=DISC_DATA,
        )
        logger.info("[system.init] ✓ DNA Lab: Calibrado (programa)")
        logger.info("[system.init] ✓ Disco: Mapeado (%s)", DISC_PATH.as_posix())
        logger.info("[system.init] ✓ Runtime: API operacional em :%s", config.get("porta", 9001))
        logger.info("=============================================================")
        logger.info("🟦 AGENTE ATIVO E VIGILANTE")
        logger.info("=============================================================")
    except Exception as exc:
        logger.warning("[Disc] contador bootstrap falhou: %s", exc)


@app.post("/missao")
async def missao(req: MissaoRequest):
    descricao = req.texto_missao()
    if len(descricao) < 3:
        raise HTTPException(status_code=400, detail="Missão inválida.")

    missao_id = f"CT-{uuid4().hex[:8].upper()}"
    inicio = time.perf_counter()
    pipeline = "fast-path"

    logger.info("=============================================================")
    logger.info("🚀 INICIO DA MISSAO")
    logger.info("=============================================================")
    logger.info("[API-Contador] [TRACE] api_id=%s", missao_id)
    logger.info(
        "[API-Contador] [REQ] api_id=%s classe=%s pipeline=%s prioridade=%s missao=\"%s\"",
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

    resposta = "Missão operacional recebida pelo contador. Use /custo/{agente}, /ciclos/{agente}, /roi/{agente} e /alerta para ações específicas."
    tempo_total_ms = int((time.perf_counter() - inicio) * 1000)

    logger.info(
        "[API-Contador] [DONE] api_id=%s pipeline=%s tempo_ms=%s tokens=%s nas=%s cpf_id=%s",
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
    logger.info("[API-Contador] [TRACE] api_id=%s", missao_id)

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
        "programa": "contador",
        "alertas_ativos": len(alertas),
        "status": "operacional",
    }


@app.get("/custo/{agente}")
async def custo_agente(agente: str):
    """Retorna custo mensal estimado de um agente via Langfuse."""
    async with httpx.AsyncClient(timeout=10) as client:
        try:
            # Consulta Langfuse API para tokens usados
            resp = await client.get(f"{LANGFUSE_URL}/api/public/metrics/usage")
            dados = resp.json() if resp.status_code == 200 else {}
        except Exception:
            dados = {}

    # Estimativa de custo: tokens * preço médio (fallback)
    tokens_estimados = dados.get(agente, {}).get("total_tokens", 0)
    custo_estimado = tokens_estimados * 0.000002  # $0.002 per 1K tokens (mistral local = $0)

    return {
        "agente": agente,
        "tokens_estimados": tokens_estimados,
        "custo_usd_estimado": round(custo_estimado, 4),
        "modelo": "mistral-local",
        "custo_modelo": 0.0,
        "nota": "Agentes locais têm custo 0 (Ollama/LiteLLM local)"
    }


@app.get("/ciclos/{agente}")
async def ciclos_agente(agente: str):
    """Retorna ciclos restantes e projeção de morte de um agente."""
    async with httpx.AsyncClient(timeout=10) as client:
        try:
            resp = await client.get(f"{ZELADOR_URL}/agentes")
            agentes_data = resp.json() if resp.status_code == 200 else {}
        except Exception:
            agentes_data = {}

    agente_info = agentes_data.get(agente, {})
    ciclos_restantes = agente_info.get("ciclos_restantes")
    ciclos_totais = agente_info.get("ciclos_totais")

    if ciclos_restantes is None:
        return {
            "agente": agente,
            "ciclos_restantes": None,
            "ciclos_totais": None,
            "imortal": True,
            "nota": "Programa ou Fundador — sem ciclos de vida"
        }

    pct = (ciclos_restantes / ciclos_totais * 100) if ciclos_totais else 0
    return {
        "agente": agente,
        "ciclos_restantes": ciclos_restantes,
        "ciclos_totais": ciclos_totais,
        "percentual_restante": round(pct, 1),
        "alerta": pct < 30,
        "critico": pct < 10,
    }


@app.get("/roi/{agente}")
async def roi_agente(agente: str):
    """Calcula ROI: receita_gerada / custo_agente."""
    custo = await custo_agente(agente)
    custo_total = custo["custo_usd_estimado"]

    return {
        "agente": agente,
        "custo_usd": custo_total,
        "receita_gerada_usd": 0.0,  # integração futura com negócios
        "roi": None,
        "nota": "Integração com métricas de negócio pendente (Fase Biblioteca)"
    }


@app.post("/alerta")
async def registrar_alerta(req: AlertaRequest):
    """Registra alerta de threshold atingido."""
    alerta = {
        "agente": req.agente,
        "tipo": req.tipo,
        "threshold": req.threshold,
        "valor_atual": req.valor_atual,
        "mensagem": req.mensagem,
        "timestamp": __import__("datetime").datetime.utcnow().isoformat(),
    }
    alertas.append(alerta)
    logger.warning(f"ALERTA [{req.tipo}] {req.agente}: {req.mensagem}")
    return {"registrado": True, "total_alertas": len(alertas)}


@app.get("/alertas")
async def listar_alertas():
    return {"alertas": alertas[-50:], "total": len(alertas)}


if __name__ == "__main__":
    import uvicorn
    porta = int(os.getenv("CONTADOR_PORT", config["porta"]))
    access_log_enabled = os.getenv("NEXUS_UVICORN_ACCESS_LOG", "false").strip().lower() in {"1", "true", "yes", "on"}
    uvicorn.run(app, host="0.0.0.0", port=porta, access_log=access_log_enabled)
