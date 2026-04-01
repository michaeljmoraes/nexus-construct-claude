"""
API REST do Deus Ex Machina — FastAPI na porta 8114.
Fundador 4: CEO dos Programas Agentes. Governa, não executa.
"""
import logging
import os
import sys
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Optional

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
logger = logging.getLogger("dem.api")

dna: dict = {}
cpf_instance: CPF = None
qdrant_client: QdrantClient = None

# Registro de Programas sob governança do DEM
PROGRAMAS: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    global dna, cpf_instance, qdrant_client, PROGRAMAS

    logger.info("🤖 Deus Ex Machina inicializando — soberano dos Programas.")

    dna_path = Path(__file__).parent / "dna.yaml"
    with open(dna_path, "r", encoding="utf-8") as f:
        dna = yaml.safe_load(f)

    # Inicializar registro de programas do DNA
    for categoria, lista in dna.get("programas_subordinados", {}).items():
        for nome in lista:
            PROGRAMAS[nome] = {
                "categoria": categoria,
                "status": "aguardando",
                "url": None,
                "ultima_checagem": None,
            }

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
    logger.info(f"✅ DEM ativo. {len(PROGRAMAS)} Programas registrados aguardando nascimento.")

    yield

    logger.info("Deus Ex Machina desligando.")


app = FastAPI(
    title="Deus Ex Machina — Nexus Construct",
    description="Fundador 4: CEO dos Programas Agentes.",
    version="1.0.0",
    lifespan=lifespan,
)


class MissaoRequest(BaseModel):
    descricao: str


class PropositoRequest(BaseModel):
    nome: str
    proposito: str
    justificativa: str


class ConflitRequest(BaseModel):
    programa_a: str
    programa_b: str
    descricao_conflito: str


class AlertaOracuoRequest(BaseModel):
    agente: str
    tipo_alerta: str
    descricao: str
    severidade: str = "medio"
    origem: str = "oraculo"
    timestamp: Optional[str] = None


@app.get("/health")
async def health():
    return {
        "status": "vivo",
        "agente": "deus_ex_machina",
        "tipo": "cosmologia",
        "programas_sob_governanca": len(PROGRAMAS),
        "timestamp": datetime.now().isoformat(),
    }


@app.get("/programas/status")
async def status_programas():
    """Retorna status de saúde de todos os Programas sob governança."""
    import asyncio

    async def check_programa(nome: str, info: dict) -> dict:
        if not info.get("url"):
            return {**info, "nome": nome, "health": "nao_iniciado"}
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                r = await client.get(f"{info['url']}/health")
                return {**info, "nome": nome, "health": "up", "http_code": r.status_code}
        except Exception as e:
            return {**info, "nome": nome, "health": "down", "erro": str(e)[:80]}

    tasks = [check_programa(nome, info) for nome, info in PROGRAMAS.items()]
    resultados = await asyncio.gather(*tasks)

    status_map = {r["nome"]: r for r in resultados}
    up = sum(1 for r in resultados if r.get("health") == "up")

    return JSONResponse({
        "programas_ativos": up,
        "programas_total": len(PROGRAMAS),
        "programas": status_map,
        "timestamp": datetime.now().isoformat(),
    })


@app.post("/programas/{programa}/missao")
async def missao_programa(programa: str, req: MissaoRequest):
    """Envia missão ativa a um Programa específico."""
    if programa not in PROGRAMAS:
        raise HTTPException(status_code=404, detail=f"Programa '{programa}' não registrado.")

    info = PROGRAMAS[programa]
    if not info.get("url"):
        raise HTTPException(status_code=503, detail=f"Programa '{programa}' sem URL registrada.")

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            r = await client.post(
                f"{info['url']}/missao",
                json={"descricao": req.descricao},
            )
            return JSONResponse({
                "programa": programa,
                "missao_enviada": req.descricao,
                "resposta_status": r.status_code,
                "resposta": r.json() if r.status_code == 200 else None,
            })
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/propor-programa")
async def propor_programa(req: PropositoRequest):
    """
    DEM propõe criação de novo Programa ao Arquiteto.
    Oráculo já validou (chamado antes desta rota).
    """
    arquiteto_url = os.getenv("ARQUITETO_URL", "http://localhost:8100")
    payload = {
        "nome": req.nome,
        "proposito": req.proposito,
        "justificativa": req.justificativa,
        "solicitante": "deus_ex_machina",
        "timestamp": datetime.now().isoformat(),
    }
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            r = await client.post(f"{arquiteto_url}/criar-agente", json=payload)
            return JSONResponse({
                "proposta_enviada": True,
                "arquiteto_status": r.status_code,
                "resultado": r.json() if r.status_code == 200 else None,
            })
    except Exception as e:
        logger.warning(f"[DEM] Arquiteto indisponível: {e}")
        return JSONResponse({"proposta_enviada": False, "erro": str(e)}, status_code=503)


@app.get("/relatorio-neo")
async def relatorio_neo():
    """
    Gera relatório de governança completo para Neo/CEO.
    Resume saúde da civilização dos Programas.
    """
    missao = (
        "Gere um relatório executivo de governança dos Programas Agentes:\n"
        f"- Total de Programas registrados: {len(PROGRAMAS)}\n"
        f"- Programas de Sistema: {', '.join(dna.get('programas_subordinados', {}).get('sistema', []))}\n"
        f"- Programas de Biblioteca: {', '.join(dna.get('programas_subordinados', {}).get('biblioteca', []))}\n"
        "Avalie: gaps de governança, Programas que precisam de atenção, recomendações estratégicas."
    )
    try:
        resultado = await cpf_instance.executar(missao)
        return JSONResponse({
            "relatorio": resultado.get("resposta", ""),
            "programas_registrados": len(PROGRAMAS),
            "timestamp": datetime.now().isoformat(),
        })
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/mediar-conflito")
async def mediar_conflito(req: ConflitRequest):
    """Arbitra conflito entre dois Programas usando o CPF do DEM."""
    missao = (
        f"MEDIAÇÃO DE CONFLITO:\n"
        f"Programa A: {req.programa_a}\n"
        f"Programa B: {req.programa_b}\n"
        f"Conflito: {req.descricao_conflito}\n\n"
        f"Como soberano, decida: qual programa está correto, por quê, e quais ações cada um deve tomar."
    )
    try:
        resultado = await cpf_instance.executar(missao)
        return JSONResponse({
            "mediacao": resultado.get("resposta", ""),
            "programas_envolvidos": [req.programa_a, req.programa_b],
            "timestamp": datetime.now().isoformat(),
        })
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/alerta-oraculo")
async def receber_alerta_oraculo(req: AlertaOracuoRequest):
    """
    Recebe alertas de propósito da Oráculo e decide a ação.
    Oráculo vê → DEM decide.
    """
    logger.warning(
        f"[DEM] Alerta da Oráculo: {req.tipo_alerta} | Agente: {req.agente} | "
        f"Severidade: {req.severidade}"
    )

    # Para severidade crítica, processa imediatamente via CPF
    if req.severidade in ("alto", "critico"):
        missao = (
            f"ALERTA CRÍTICO DA ORÁCULO:\n"
            f"Agente: {req.agente}\n"
            f"Tipo: {req.tipo_alerta}\n"
            f"Descrição: {req.descricao}\n\n"
            f"Qual a ação imediata do DEM? Decida agora."
        )
        try:
            resultado = await cpf_instance.executar(missao)
            return JSONResponse({
                "alerta_recebido": True,
                "acao_imediata": resultado.get("resposta", ""),
                "severidade": req.severidade,
            })
        except Exception as e:
            logger.error(f"[DEM] Erro ao processar alerta crítico: {e}")

    return JSONResponse({
        "alerta_recebido": True,
        "acao": "registrado_para_revisao",
        "agente": req.agente,
        "severidade": req.severidade,
    })


@app.post("/registrar-programa")
async def registrar_programa(nome: str, url: str, categoria: str = "sistema"):
    """
    Registra novo Programa sob governança do DEM.
    Chamado pelo Arquiteto após criar um Programa.
    """
    PROGRAMAS[nome] = {
        "categoria": categoria,
        "status": "ativo",
        "url": url,
        "ultima_checagem": datetime.now().isoformat(),
    }
    logger.info(f"[DEM] Programa registrado: {nome} ({categoria}) → {url}")
    return JSONResponse({
        "registrado": True,
        "nome": nome,
        "categoria": categoria,
        "url": url,
        "total_programas": len(PROGRAMAS),
    })


@app.post("/missao")
async def receber_missao_livre(body: dict):
    """Aceita qualquer missão livre para o DEM processar."""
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
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("DEM_PORT", "8114")))
