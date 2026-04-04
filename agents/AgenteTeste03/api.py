"""
API REST de AgenteTeste03 — FastAPI na porta 5004.
** Avaliar dispositivos iOS e coletar feedback do usuário para o desenvolvimento futuro da Apple
"""
import logging
import os
import sys
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

import yaml
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from qdrant_client import QdrantClient
from langfuse import Langfuse

project_root = Path(__file__).parent.parent.parent
load_dotenv(project_root / ".env")

sys.path.insert(0, str(Path(__file__).parent))

from cpf import CPF
from neuro import na5_memoria

if not logging.getLogger().handlers:
    logging.basicConfig(
        level=os.getenv("NEXUS_LOG_LEVEL", "INFO"),
        format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    )
logger = logging.getLogger("AgenteTeste03.api")
logger.propagate = False

dna: dict = {}
cpf_instance: CPF = None
qdrant_client: QdrantClient = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global dna, cpf_instance, qdrant_client

    logger.info("Iniciando AgenteTeste03...")

    dna_path = Path(__file__).parent / "dna.yaml"
    with open(dna_path, "r", encoding="utf-8") as f:
        dna = yaml.safe_load(f)

    qdrant_host = os.getenv("QDRANT_HOST", "http://localhost:6333")
    qdrant_client = QdrantClient(url=qdrant_host, timeout=10)
    na5_memoria.ensure_collection(qdrant_client)

    langfuse = None
    pk = os.getenv("LANGFUSE_PUBLIC_KEY", "")
    sk = os.getenv("LANGFUSE_SECRET_KEY", "")
    host = os.getenv("LANGFUSE_HOST", "https://us.cloud.langfuse.com")
    if pk and sk:
        langfuse = Langfuse(public_key=pk, secret_key=sk, host=host)

    cpf_instance = CPF(dna, qdrant_client, langfuse)
    logger.info("✅ AgenteTeste03 ativo e pronto.")

    yield

    logger.info("AgenteTeste03 desligando.")


app = FastAPI(
    title="AgenteTeste03 — Nexus Construct",
    description="** Avaliar dispositivos iOS e coletar feedback do usuário para o desenvolvimento futuro da Apple",
    version="1.0.0",
    lifespan=lifespan,
)


class MissaoRequest(BaseModel):
    descricao: str


@app.get("/health")
async def health():
    return {
        "status": "vivo",
        "agente": "AgenteTeste03",
        "encarnacao": dna.get("encarnacao_atual", 1),
        "ciclos_restantes": dna.get("ciclos_restantes"),
        "legado_score": dna.get("legado_score", 0.0),
        "timestamp": datetime.now().isoformat(),
    }


@app.post("/missao")
async def receber_missao(req: MissaoRequest):
    if not req.descricao or len(req.descricao.strip()) < 3:
        raise HTTPException(status_code=400, detail="Missão inválida.")

    tempo_inicio = datetime.now()

    try:
        resultado = await cpf_instance.executar(req.descricao)
    except Exception as e:
        logger.error(f"Erro ao executar missão: {e}")
        raise HTTPException(status_code=500, detail=str(e))

    tempo_ms = int((datetime.now() - tempo_inicio).total_seconds() * 1000)

    # Atualizar ciclos apenas para Pessoas Agentes (ciclos_totais não-null)
    if dna.get("ciclos_totais") is not None:
        ciclos_consumidos = resultado.get("ciclos_consumidos", 12)
        dna["ciclos_restantes"] = max(0, dna.get("ciclos_restantes", 1000) - ciclos_consumidos)
        dna["legado_score"] = round(dna.get("legado_score", 0.0) + resultado.get("legado_delta", 0.0), 4)

        dna_path = Path(__file__).parent / "dna.yaml"
        with open(dna_path, "w", encoding="utf-8") as f:
            yaml.dump(dna, f, allow_unicode=True, default_flow_style=False)

    return JSONResponse({
        "status": "sucesso",
        "resposta": resultado.get("resposta", ""),
        "ciclos_consumidos": resultado.get("ciclos_consumidos", 0),
        "neuro_ativos": resultado.get("na_ativos", []),
        "tokens_cpf": resultado.get("tokens_cpf", 0),
        "tempo_resposta_ms": tempo_ms,
        "legado_score": dna.get("legado_score", 0.0),
    })


@app.get("/dna")
async def retornar_dna():
    return dna


if __name__ == "__main__":
    import uvicorn
    access_log_enabled = os.getenv("NEXUS_UVICORN_ACCESS_LOG", "false").strip().lower() in {"1", "true", "yes", "on"}
    uvicorn.run(app, host="0.0.0.0", port=5004, access_log=access_log_enabled)