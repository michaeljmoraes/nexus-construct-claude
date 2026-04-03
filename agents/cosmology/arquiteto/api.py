"""
API REST do Arquiteto — FastAPI na porta 8100.
Fundador 2: cria agentes, gera DNA + 7 NeuroAgentes + API. O construtor da civilização.
"""
import logging
import os
import re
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

    nome_final = _resolver_nome_agente(req.nome, req.tipo)
    porta_final = _resolver_porta(req.porta, req.tipo)
    logger.info(f"[Arquiteto] Criando agente: {nome_final} (tipo={req.tipo}, porta={porta_final})")

    # Montar DNA completo
    agente_dna = {
        "name": nome_final,
        "tipo": req.tipo,
        "subtipo": "pessoa" if req.tipo == "pessoa" else req.tipo,
        "encarnacao_atual": 1,
        "ciclos_totais": req.ciclos_totais,
        "ciclos_restantes": req.ciclos_totais,
        "legado_score": 0.0,
        "casa": f"vila_{nome_final}" if req.tipo == "pessoa" else "cosmologia_nucleo",
        "territorio": nome_final,
        "proposito": req.proposito,
        "porta": porta_final,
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
        "akashico_collection": f"akashico_{nome_final}",
        "missoes_especializadas": req.missoes_especializadas,
    }

    if req.personalidade:
        agente_dna["personalidade"] = req.personalidade

    if req.extra:
        agente_dna.update(req.extra)

    # Gerar todos os arquivos via NeuroGenerator
    try:
        generator = NeuroGenerator()
        resultado = await generator.generate_all(nome_final, agente_dna)
    except Exception as e:
        logger.error(f"[Arquiteto] Erro ao gerar agente {nome_final}: {e}")
        raise HTTPException(status_code=500, detail=f"Erro na geração: {str(e)}")

    # Gerar cpf.py (cópia do template de cpf)
    cpf_gerado = await _gerar_cpf(nome_final, agente_dna)

    # Registrar nascimento no Obsidian vault
    await _registrar_obsidian(nome_final, agente_dna)

    # Arquiteto aciona Zelador para implantar o agente
    implantacao = await _solicitar_implantacao_zelador(
        nome=nome_final,
        tipo=req.tipo,
        porta=porta_final,
    )

    return JSONResponse({
        "status": "criado",
        "agente": nome_final,
        "tipo": req.tipo,
        "porta": porta_final,
        "arquivos_criados": resultado["total_files"] + (1 if cpf_gerado else 0),
        "neuro_files": resultado["neuro_files"],
        "dna_file": resultado["dna_file"],
        "api_file": resultado["api_file"],
        "cpf_file": cpf_gerado,
        "implantacao": implantacao,
        "proximo_passo": f"Aguardar implantação do Zelador e validar http://localhost:{porta_final}/health",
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


def _resolver_nome_agente(nome_sugerido: str, tipo: str) -> str:
    """Resolve nome final do agente; para pedidos genéricos gera próximo AgenteTesteNN."""
    nome_limpo = (nome_sugerido or "").strip()
    if tipo != "pessoa":
        return nome_limpo or "AgenteSistema"

    if nome_limpo and not re.fullmatch(r"agente(?:teste|test|dna)?", nome_limpo, flags=re.IGNORECASE):
        return nome_limpo

    agents_root = _agents_root()
    maior = 0
    if agents_root.exists():
        for child in agents_root.iterdir():
            if not child.is_dir():
                continue
            match = re.fullmatch(r"AgenteTeste(\d+)", child.name)
            if match:
                maior = max(maior, int(match.group(1)))

    return f"AgenteTeste{maior + 1:02d}"


def _portas_em_uso() -> set[int]:
    """Lista portas já declaradas nos DNAs de agentes existentes."""
    portas: set[int] = set()
    agents_root = _agents_root()
    if not agents_root.exists():
        return portas

    for dna_file in agents_root.rglob("dna.yaml"):
        try:
            with open(dna_file, "r", encoding="utf-8") as handle:
                payload = yaml.safe_load(handle) or {}
            porta = payload.get("porta")
            if isinstance(porta, int) and porta > 0:
                portas.add(porta)
        except Exception:
            continue

    return portas


def _resolver_porta(porta_sugerida: int, tipo: str) -> int:
    """Resolve porta final de forma autônoma quando não vier explícita."""
    portas_usadas = _portas_em_uso()

    if porta_sugerida > 0 and porta_sugerida not in portas_usadas:
        return porta_sugerida

    if tipo == "pessoa":
        for porta in range(5002, 6000):
            if porta not in portas_usadas:
                return porta
    else:
        for porta in range(8200, 9000):
            if porta not in portas_usadas:
                return porta

    raise HTTPException(status_code=503, detail="Nenhuma porta livre encontrada para implantação")


def _agents_root() -> Path:
    """Resolve writable agents root in container or local workspace."""
    configured = os.getenv("NEXUS_AGENTS_ROOT")
    if configured:
        return Path(configured)

    for candidate in (Path("/app/agents"), Path("/agents"), project_root / "agents"):
        if candidate.exists():
            return candidate

    return project_root / "agents"


async def _gerar_cpf(agent_name: str, agente_dna: dict) -> Optional[str]:
    """Copies the CPF template to the new agent's directory."""
    try:
        tipo = agente_dna.get("tipo", "pessoa")
        agents_root = _agents_root()
        if tipo == "cosmologia":
            agent_dir = agents_root / "cosmology" / agent_name
        elif tipo == "programa":
            agent_dir = agents_root / "programas" / agent_name
        else:
            agent_dir = agents_root / agent_name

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


async def _solicitar_implantacao_zelador(nome: str, tipo: str, porta: int) -> dict:
    """Solicita ao Zelador a implantação do agente recém-criado."""
    import httpx

    zelador_url = os.getenv("ZELADOR_URL", "http://nexus-zelador:9002")
    payload = {
        "nome": nome,
        "tipo": tipo,
        "porta": porta,
    }

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(f"{zelador_url}/implantar-agente", json=payload)
            try:
                body = response.json()
            except Exception:
                body = {"raw": response.text}

        return {
            "status_code": response.status_code,
            "ok": response.is_success,
            "destino": "zelador",
            "url": zelador_url,
            "resposta": body,
        }
    except Exception as exc:
        logger.warning(f"[Arquiteto] Falha ao solicitar implantação ao Zelador: {exc}")
        return {
            "status_code": 0,
            "ok": False,
            "destino": "zelador",
            "url": zelador_url,
            "erro": str(exc),
        }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("ARQUITETO_PORT", "8100")))
