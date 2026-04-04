"""
API REST de Story — FastAPI na porta 8001.
Endpoints: /health, /missao, /dna, /akashico
"""
import logging
import os
import sys
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Optional

import yaml
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from qdrant_client import QdrantClient
from langfuse import Langfuse

# Carregar .env da raiz do projeto
project_root = Path(__file__).parent.parent.parent
load_dotenv(project_root / ".env")

# Adicionar diretório atual e project root ao path
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(project_root))

from cpf import CPF
from neuro import na5_memoria

if not logging.getLogger().handlers:
    logging.basicConfig(
        level=os.getenv("NEXUS_LOG_LEVEL", "INFO"),
        format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    )
logger = logging.getLogger("story.api")
logger.propagate = False

# ── Globals ──────────────────────────────────────────────────────────────────
dna: dict = {}
cpf_instance: CPF = None
qdrant_client: QdrantClient = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Inicializa Story na startup."""
    global dna, cpf_instance, qdrant_client

    logger.info("🟢 Iniciando Story...")

    # Carregar DNA
    dna_path = Path(__file__).parent / "dna.yaml"
    with open(dna_path, "r", encoding="utf-8") as f:
        dna = yaml.safe_load(f)
    logger.info(f"DNA carregado: {dna['name']} (encarnação {dna['encarnacao_atual']})")

    # Conectar ao Qdrant
    qdrant_host = os.getenv("QDRANT_HOST", "http://localhost:6333")
    qdrant_client = QdrantClient(url=qdrant_host, timeout=10)
    na5_memoria.ensure_collection(qdrant_client)
    logger.info(f"Qdrant conectado: {qdrant_host}")

    # Conectar ao Langfuse (opcional)
    langfuse = None
    pk = os.getenv("LANGFUSE_PUBLIC_KEY", "")
    sk = os.getenv("LANGFUSE_SECRET_KEY", "")
    host = os.getenv("LANGFUSE_HOST", "https://us.cloud.langfuse.com")
    if pk and sk:
        langfuse = Langfuse(public_key=pk, secret_key=sk, host=host)
        logger.info("Langfuse conectado.")

    # Instanciar CPF
    cpf_instance = CPF(dna, qdrant_client, langfuse)
    logger.info("✅ Story viva e pronta para missões.")

    yield

    # Shutdown
    logger.info("Story desligando...")
    if langfuse:
        langfuse.flush()


app = FastAPI(
    title="Story — Nexus Construct",
    description="Agente criadora de conteúdo da civilização Nexus.",
    version="1.0.0",
    lifespan=lifespan,
)


# ── Models ────────────────────────────────────────────────────────────────────
class MissaoRequest(BaseModel):
    descricao: Optional[str] = None
    missao: Optional[str] = None
    prioridade: Optional[str] = None

    def texto_missao(self) -> str:
        """Normaliza os formatos de entrada para o texto único da missão."""
        return (self.descricao or self.missao or "").strip()


# ── Endpoints ─────────────────────────────────────────────────────────────────
@app.get("/health")
async def health():
    """Status de vida de Story."""
    return {
        "status": "vivo",
        "agente": dna.get("name", "story"),
        "encarnacao": dna.get("encarnacao_atual", 1),
        "ciclos_restantes": dna.get("ciclos_restantes", 1000),
        "ciclos_totais": dna.get("ciclos_totais", 1000),
        "legado_score": dna.get("legado_score", 0.0),
        "timestamp": datetime.now().isoformat(),
    }


@app.post("/missao")
async def receber_missao(req: MissaoRequest):
    """Recebe uma missão, executa o CPF e retorna a resposta de Story."""
    missao = req.texto_missao()

    if not missao or len(missao) < 3:
        raise HTTPException(status_code=400, detail="Missão inválida.")

    tempo_inicio = datetime.now()

    try:
        resultado = await cpf_instance.executar(missao)
    except Exception as e:
        logger.error(f"Erro ao executar missão: {e}")
        raise HTTPException(status_code=500, detail=str(e))

    tempo_ms = int((datetime.now() - tempo_inicio).total_seconds() * 1000)

    # Atualizar ciclos e legado no DNA em memória
    ciclos_consumidos = resultado.get("ciclos_consumidos", 12)
    dna["ciclos_restantes"] = max(0, dna.get("ciclos_restantes", 1000) - ciclos_consumidos)
    dna["legado_score"] = round(
        dna.get("legado_score", 0.0) + resultado.get("legado_delta", 0.0), 4
    )

    # Persistir DNA atualizado
    dna_path = Path(__file__).parent / "dna.yaml"
    with open(dna_path, "w", encoding="utf-8") as f:
        yaml.dump(dna, f, allow_unicode=True, default_flow_style=False)

    return JSONResponse({
        "status": "sucesso",
        "resposta": resultado.get("resposta", ""),
        "ciclos_consumidos": ciclos_consumidos,
        "ciclos_restantes": dna["ciclos_restantes"],
        "neuro_ativos": resultado.get("na_ativos", []),
        "tokens_cpf": resultado.get("tokens_cpf", 0),
        "tempo_resposta_ms": tempo_ms,
        "legado_score": dna["legado_score"],
        "modo_defensivo": resultado.get("modo_defensivo", False),
    })


@app.get("/dna")
async def retornar_dna():
    """Retorna o DNA atual de Story."""
    return dna


@app.get("/akashico")
async def consultar_akashico(query: str):
    """Busca memórias no Akáshico pessoal de Story."""
    if not query:
        raise HTTPException(status_code=400, detail="Query necessária.")
    try:
        vetor = na5_memoria.embed(query)
        resultados = qdrant_client.search(
            collection_name=na5_memoria.COLLECTION_NAME,
            query_vector=vetor,
            limit=5,
        )
        return [
            {
                "missao": r.payload.get("missao", ""),
                "resposta": r.payload.get("resposta", ""),
                "score": round(r.score, 3),
            }
            for r in resultados
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    access_log_enabled = os.getenv("NEXUS_UVICORN_ACCESS_LOG", "false").strip().lower() in {"1", "true", "yes", "on"}
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("STORY_PORT", "8001")), access_log=access_log_enabled)
