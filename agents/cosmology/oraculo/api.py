"""
API REST da Oráculo — FastAPI na porta 8101.
Fundadora 3: valida propósitos, prevê trajetórias, monitora alinhamento.
"""
import logging
import os
import sys
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

import httpx
import yaml
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from qdrant_client import QdrantClient
from langfuse import Langfuse

project_root = Path(__file__).parent.parent.parent.parent
load_dotenv(project_root / ".env")

sys.path.insert(0, str(Path(__file__).parent))

from cpf import CPF
from neuro import na5_memoria

logging.basicConfig(
    level=os.getenv("NEXUS_LOG_LEVEL", "INFO"),
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
logger = logging.getLogger("oraculo.api")

dna: dict = {}
cpf_instance: CPF = None
qdrant_client: QdrantClient = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global dna, cpf_instance, qdrant_client

    logger.info("🟢 Oráculo inicializando — validadora de propósitos.")

    dna_path = Path(__file__).parent / "dna.yaml"
    with open(dna_path, "r", encoding="utf-8") as f:
        dna = yaml.safe_load(f)
    logger.info(f"DNA carregado: {dna['name']}")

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
    logger.info("✅ Oráculo ativa e pronta para validar propósitos.")

    yield

    logger.info("Oráculo desligando.")


app = FastAPI(
    title="Oráculo — Nexus Construct",
    description="Fundadora 3: valida propósitos e prevê trajetórias dos agentes.",
    version="1.0.0",
    lifespan=lifespan,
)


class ValidarPropositoRequest(BaseModel):
    nome: str
    proposito: str
    contexto: str = ""


class PreverTrajetoriaRequest(BaseModel):
    agente: str
    historico: list = []
    missoes_recentes: list = []


class AlertaDEMRequest(BaseModel):
    agente: str
    tipo_alerta: str
    descricao: str
    severidade: str = "medio"


@app.get("/health")
async def health():
    return {
        "status": "vivo",
        "agente": "oraculo",
        "tipo": "cosmologia",
        "timestamp": datetime.now().isoformat(),
    }


@app.post("/validar-proposito")
async def validar_proposito(req: ValidarPropositoRequest):
    """
    Valida se um agente proposto tem propósito claro, único e necessário.
    Chamado pelo Arquiteto antes de criar qualquer agente.
    """
    missao = (
        f"VALIDAR PROPÓSITO DO AGENTE:\n"
        f"Nome: {req.nome}\n"
        f"Propósito declarado: {req.proposito}\n"
        f"Contexto adicional: {req.contexto}\n\n"
        f"Avalie: (1) O propósito é claro? (2) É único — não duplica outro agente existente? "
        f"(3) É necessário para a civilização agora? "
        f"Retorne: aprovado: true/false, justificativa, recomendações se negado."
    )

    try:
        resultado = await cpf_instance.executar(missao)
        resposta = resultado.get("resposta", "")

        # Tenta detectar aprovação no texto
        aprovado = any(
            kw in resposta.lower()
            for kw in ["aprovado: true", "aprovado:true", "propósito claro", "recomendo aprovação"]
        )

        return JSONResponse({
            "aprovado": aprovado,
            "agente": req.nome,
            "avaliacao": resposta,
            "timestamp": datetime.now().isoformat(),
        })
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/prever-trajetoria")
async def prever_trajetoria(req: PreverTrajetoriaRequest):
    """
    Prevê a trajetória de alinhamento de um agente dado seu histórico.
    MiroFish-like: swarm prediction baseada em padrões anteriores.
    """
    historico_str = "\n".join(req.historico[-5:]) if req.historico else "sem histórico"
    missoes_str = "\n".join(req.missoes_recentes[-3:]) if req.missoes_recentes else "sem missões recentes"

    missao = (
        f"PREVER TRAJETÓRIA DO AGENTE: {req.agente}\n"
        f"Histórico recente:\n{historico_str}\n"
        f"Missões recentes:\n{missoes_str}\n\n"
        f"Analise: (1) O agente está seguindo seu propósito declarado? "
        f"(2) Há sinais de desvio? (3) Qual a trajetória provável nas próximas 100 missões? "
        f"Retorne predição com confiança 0.0-1.0."
    )

    try:
        resultado = await cpf_instance.executar(missao)
        return JSONResponse({
            "agente": req.agente,
            "predicao": resultado.get("resposta", ""),
            "timestamp": datetime.now().isoformat(),
        })
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/visao/{agente}")
async def visao_agente(agente: str):
    """Retorna a visão da Oráculo sobre um agente específico (busca no Akáshico)."""
    try:
        vetor = na5_memoria.embed(f"propósito trajetória alinhamento {agente}")
        resultados = qdrant_client.search(
            collection_name=na5_memoria.COLLECTION_NAME,
            query_vector=vetor,
            limit=3,
            score_threshold=0.3,
        )
        visoes = [
            {
                "avaliacao": r.payload.get("resposta", "")[:400],
                "score": round(r.score, 3),
            }
            for r in resultados
        ]
        return JSONResponse({"agente": agente, "visoes": visoes})
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/alerta-dem")
async def alerta_dem(req: AlertaDEMRequest):
    """
    Envia alerta de propósito ao Deus Ex Machina.
    Oráculo detecta desvio → DEM decide a ação.
    """
    dem_url = os.getenv("DEM_URL", "http://localhost:8114")
    payload = {
        "origem": "oraculo",
        "agente": req.agente,
        "tipo_alerta": req.tipo_alerta,
        "descricao": req.descricao,
        "severidade": req.severidade,
        "timestamp": datetime.now().isoformat(),
    }
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.post(f"{dem_url}/alerta-oraculo", json=payload)
            return JSONResponse({
                "enviado": True,
                "dem_status": r.status_code,
                "payload": payload,
            })
    except Exception as e:
        logger.warning(f"[Oráculo] DEM indisponível para receber alerta: {e}")
        return JSONResponse({
            "enviado": False,
            "erro": str(e),
            "payload": payload,
        })


@app.post("/missao")
async def receber_missao_livre(body: dict):
    """Aceita qualquer missão livre para a Oráculo processar."""
    descricao = body.get("descricao", "")
    if not descricao:
        raise HTTPException(status_code=400, detail="Missão sem descrição.")
    try:
        resultado = await cpf_instance.executar(descricao)
        return JSONResponse({"status": "sucesso", "resposta": resultado.get("resposta", "")})
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("ORACULO_PORT", "8101")))
