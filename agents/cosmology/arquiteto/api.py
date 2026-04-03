"""
API REST do Arquiteto — FastAPI na porta 8100.
Fundador 2: cria agentes, gera DNA + 7 NeuroAgentes + API. O construtor da civilização.
"""
import logging
import os
import sys
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Optional, Any

import yaml
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from qdrant_client import QdrantClient
from langfuse import Langfuse

# Adjust sys.path to find shared module
project_root = Path(__file__).parent.parent.parent.parent
load_dotenv(project_root / ".env")
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(Path(__file__).parent))

from cpf import CPF
from neuro import na5_memoria

logging.basicConfig(
    level=os.getenv("NEXUS_LOG_LEVEL", "INFO"),
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
logger = logging.getLogger("arquiteto.api")

dna: dict = {}
cpf_instance: CPF = None
qdrant_client: QdrantClient = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global dna, cpf_instance, qdrant_client

    logger.info("🔵 Arquiteto inicializando — construtor da civilização.")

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
    logger.info("✅ Arquiteto ativo e pronto para criar agentes.")

    yield

    logger.info("Arquiteto desligando.")


app = FastAPI(
    title="Arquiteto — Nexus Construct",
    description="Fundador 2: cria agentes completos com DNA + 7 NeuroAgentes + API.",
    version="1.0.0",
    lifespan=lifespan,
)


# ── Models ────────────────────────────────────────────────────────────────────

class CriarAgenteRequest(BaseModel):
    nome: str
    tipo: str = "pessoa"                     # pessoa | programa | cosmologia
    proposito: str
    contexto: str = ""
    porta: int = 8200
    ciclos_totais: Optional[int] = 1000      # None para cosmologia/programas
    qi_nivel: str = "medio"                  # baixo | medio | alto | genius
    qe_nivel: str = "medio"
    criatividade: str = "media"
    personalidade: Optional[dict] = None
    missoes_especializadas: list[str] = []
    neuro_weights: Optional[dict] = None
    # DNA extra fields
    extra: Optional[dict[str, Any]] = None


class MissaoRequest(BaseModel):
    descricao: str


# ── Endpoints ─────────────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    return {
        "status": "vivo",
        "agente": "arquiteto",
        "tipo": "cosmologia",
        "timestamp": datetime.now().isoformat(),
    }


@app.post("/criar-agente")
async def criar_agente(req: CriarAgenteRequest):
    """
    Cria um novo agente completo:
    1. Monta o dna.yaml com os parâmetros recebidos
    2. Gera os 7 arquivos NeuroAgentes via NeuroGenerator
    3. Gera api.py + requirements.txt + cpf.py
    4. Notifica Zelador para registrar o novo agente
    5. Retorna lista de arquivos criados
    """
    from shared.arquiteto.neuro_generator import NeuroGenerator

    logger.info(f"[Arquiteto] Criando agente: {req.nome} (tipo={req.tipo})")

    # Montar DNA completo
    agente_dna = {
        "name": req.nome,
        "tipo": req.tipo,
        "subtipo": "pessoa" if req.tipo == "pessoa" else req.tipo,
        "encarnacao_atual": 1,
        "ciclos_totais": req.ciclos_totais,
        "ciclos_restantes": req.ciclos_totais,
        "legado_score": 0.0,
        "casa": f"vila_{req.nome}" if req.tipo == "pessoa" else "cosmologia_nucleo",
        "territorio": req.nome,
        "proposito": req.proposito,
        "porta": req.porta,
        "qi_nivel": req.qi_nivel,
        "qe_nivel": req.qe_nivel,
        "criatividade": req.criatividade,
        "cpf_modelo_inicial": _modelo_para_qi(req.qi_nivel),
        "neuro_weights": req.neuro_weights or _default_weights(),
        "modelos_neuro": {
            "na2": "deepseek-coder-local",
            "na3": "mistral-local",
            "na4": "qwen-local",
            "na6": "phi3-local",
        },
        "akashico_collection": f"akashico_{req.nome}",
        "missoes_especializadas": req.missoes_especializadas,
    }

    if req.personalidade:
        agente_dna["personalidade"] = req.personalidade

    if req.extra:
        agente_dna.update(req.extra)

    # Gerar todos os arquivos via NeuroGenerator
    try:
        generator = NeuroGenerator()
        resultado = await generator.generate_all(req.nome, agente_dna)
    except Exception as e:
        logger.error(f"[Arquiteto] Erro ao gerar agente {req.nome}: {e}")
        raise HTTPException(status_code=500, detail=f"Erro na geração: {str(e)}")

    # Gerar cpf.py (cópia do template de cpf)
    cpf_gerado = await _gerar_cpf(req.nome, agente_dna)

    # Registrar nascimento no Obsidian vault
    await _registrar_obsidian(req.nome, agente_dna)

    # Notificar Zelador para registrar o agente
    await _notificar_zelador(req.nome, f"http://localhost:{req.porta}")

    return JSONResponse({
        "status": "criado",
        "agente": req.nome,
        "tipo": req.tipo,
        "porta": req.porta,
        "arquivos_criados": resultado["total_files"] + (1 if cpf_gerado else 0),
        "neuro_files": resultado["neuro_files"],
        "dna_file": resultado["dna_file"],
        "api_file": resultado["api_file"],
        "cpf_file": cpf_gerado,
        "proximo_passo": f"cd agents/{req.nome} && pip install -r requirements.txt && python api.py",
        "timestamp": datetime.now().isoformat(),
    })


@app.post("/missao")
async def receber_missao(req: MissaoRequest):
    """Missão de design livre para o Arquiteto processar."""
    if not req.descricao or len(req.descricao.strip()) < 3:
        raise HTTPException(status_code=400, detail="Missão inválida.")

    try:
        resultado = await cpf_instance.executar(req.descricao)
        return JSONResponse({
            "status": "sucesso",
            "resposta": resultado.get("resposta", ""),
            "na_ativos": resultado.get("na_ativos", []),
        })
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/dna")
async def retornar_dna():
    return dna


# ── Helpers ───────────────────────────────────────────────────────────────────

def _modelo_para_qi(qi_nivel: str) -> str:
    """CPF model selection based on qi_nivel."""
    return {
        "baixo":  "phi3-local",
        "medio":  "mistral-local",
        "alto":   "mistral-local",    # → claude-haiku when credits available
        "genius": "mistral-local",    # → claude-sonnet when credits available
    }.get(qi_nivel, "mistral-local")


def _default_weights() -> dict:
    return {
        "na1_cpf": 0.40,
        "na2_technical": 0.25,
        "na3_intuitive": 0.15,
        "na4_emotional": 0.10,
        "na5_memory": 0.05,
        "na6_executor": 0.05,
        "na7_primitive": 1.00,
    }


async def _gerar_cpf(agent_name: str, agente_dna: dict) -> Optional[str]:
    """Copies the CPF template to the new agent's directory."""
    try:
        tipo = agente_dna.get("tipo", "pessoa")
        if tipo == "cosmologia":
            agent_dir = project_root / "agents" / "cosmology" / agent_name
        elif tipo == "programa":
            agent_dir = project_root / "agents" / "programas" / agent_name
        else:
            agent_dir = project_root / "agents" / agent_name

        # Read the Arquiteto's own cpf.py as a template base
        cpf_template = Path(__file__).parent / "cpf.py"
        if not cpf_template.exists():
            return None

        cpf_content = cpf_template.read_text(encoding="utf-8")
        # Adapt: change 'missao_arquiteto' trace name to the agent's name
        cpf_content = cpf_content.replace(
            '"missao_arquiteto"',
            f'"missao_{agent_name}"',
        )
        # Remove the agente_alvo field (only Arquiteto needs it)
        # Keep it generic — the template already works for standard agents

        cpf_file = agent_dir / "cpf.py"
        cpf_file.write_text(cpf_content, encoding="utf-8")
        return str(cpf_file)
    except Exception as e:
        logger.warning(f"[Arquiteto] Erro ao gerar cpf.py para {agent_name}: {e}")
        return None


async def _registrar_obsidian(nome: str, agente_dna: dict) -> None:
    """Registra nascimento do agente no Obsidian vault (infra/obsidian/) via ObsidianWriter."""
    try:
        from shared.obsidian.obsidian_writer import ObsidianWriter
        obs = ObsidianWriter()
        await obs.registrar_nascimento(nome, agente_dna)
        logger.info(f"[Arquiteto] Obsidian: nascimento de '{nome}' registrado.")
    except Exception as e:
        logger.warning(f"[Arquiteto] Erro ao registrar no Obsidian: {e}")


async def _notificar_zelador(nome: str, url: str) -> None:
    """Notifica Zelador para registrar o novo agente no mapa de monitoramento."""
    import httpx
    zelador_url = os.getenv("ZELADOR_URL", "http://localhost:9002")
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            await client.post(
                f"{zelador_url}/registrar-agente",
                params={"nome": nome, "url": url},
            )
        logger.info(f"[Arquiteto] Zelador notificado: {nome} registrado.")
    except Exception as e:
        logger.warning(f"[Arquiteto] Zelador indisponível para registrar {nome}: {e}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("ARQUITETO_PORT", "8100")))
