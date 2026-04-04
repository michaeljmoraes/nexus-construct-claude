"""
Tradutor — Programa de Sistema (porta 9005)
Ponte entre consciências: adapta mensagens entre agentes com perfis diferentes.
Único Programa de Sistema com NA4 emocional ativo.
"""
import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from openai import AsyncOpenAI

from shared.disc import ensure_program_disc, install_program_continuity_middleware, load_yaml_disc

if not logging.getLogger().handlers:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [tradutor] %(levelname)s: %(message)s")
logger = logging.getLogger(__name__)
logger.propagate = False

CONFIG_PATH = Path(__file__).parent / "config.yaml"
config = yaml.safe_load(CONFIG_PATH.read_text())
DISC_PATH = Path(__file__).with_name("disc.yaml")
DISC_DATA: dict[str, Any] = load_yaml_disc(DISC_PATH)

app = FastAPI(title="Tradutor", description=config["proposito"], version="1.0.0")
install_program_continuity_middleware(app, name=config["name"], disc=DISC_DATA, logger_obj=logger)

LITELLM_URL = os.getenv("NEXUS_LITELLM_URL", os.getenv("LITELLM_URL", "http://host.docker.internal:11434"))
LITELLM_KEY = os.getenv("LITELLM_MASTER_KEY", "")

llm = AsyncOpenAI(base_url=f"{LITELLM_URL}/v1", api_key=LITELLM_KEY)

# Perfis neurológicos conhecidos
PERFIS = {
    "story": {"mbti": "ENFP", "neurologico": "tdah", "qi": "medio", "qe": "alto"},
    "zelador": {"mbti": "ISTJ", "neurologico": "neurotypico", "qi": "medio", "qe": "medio"},
    "arquiteto": {"mbti": "INTJ", "neurologico": "2e", "qi": "alto", "qe": "medio"},
    "oraculo": {"mbti": "INFJ", "neurologico": "neurotypico", "qi": "alto", "qe": "alto"},
    "deus_ex_machina": {"mbti": "ENTJ", "neurologico": "neurotypico", "qi": "alto", "qe": "medio"},
}

traducoes: list[dict] = []


class TraducaoRequest(BaseModel):
    agente_origem: str
    agente_destino: str
    mensagem: str
    contexto: str = ""


class MediacaoRequest(BaseModel):
    agente_a: str
    agente_b: str
    ponto_conflito: str
    posicao_a: str
    posicao_b: str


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
        logger.warning("[Disc] tradutor bootstrap falhou: %s", exc)


@app.get("/metricas")
async def metricas():
    return {
        "programa": "tradutor",
        "traducoes_realizadas": len(traducoes),
        "perfis_conhecidos": list(PERFIS.keys()),
        "status": "operacional",
    }


@app.post("/traduzir")
async def traduzir_mensagem(req: TraducaoRequest):
    """Adapta mensagem de agente_origem para o estilo de agente_destino."""
    perfil_origem = PERFIS.get(req.agente_origem, {"mbti": "desconhecido", "neurologico": "desconhecido"})
    perfil_destino = PERFIS.get(req.agente_destino, {"mbti": "desconhecido", "neurologico": "desconhecido"})

    prompt = (
        f"Você é o Tradutor do Nexus Construct — especialista em comunicação entre perfis neurológicos.\n\n"
        f"Mensagem original de '{req.agente_origem}' (perfil: {perfil_origem}):\n{req.mensagem}\n\n"
        f"Adapte para '{req.agente_destino}' (perfil: {perfil_destino}).\n"
        f"Contexto adicional: {req.contexto}\n\n"
        f"Regras:\n"
        f"- Preserve o conteúdo essencial\n"
        f"- Adapte o tom, velocidade e estilo ao perfil de destino\n"
        f"- TDAH precisa de clareza e energia; TEA prefere estrutura e literalidade\n"
        f"- ENTJ quer decisão; ENFP quer possibilidades\n\n"
        f"Retorne apenas a mensagem adaptada, sem explicações."
    )

    try:
        resp = await llm.chat.completions.create(
            model="mistral-local",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=500,
        )
        mensagem_adaptada = resp.choices[0].message.content
    except Exception as e:
        mensagem_adaptada = req.mensagem  # fallback: retorna original

    traducao = {
        "id": len(traducoes) + 1,
        "timestamp": datetime.utcnow().isoformat(),
        "origem": req.agente_origem,
        "destino": req.agente_destino,
        "original": req.mensagem,
        "adaptada": mensagem_adaptada,
    }
    traducoes.append(traducao)
    return {"mensagem_adaptada": mensagem_adaptada, "traducao_id": traducao["id"]}


@app.post("/mediar")
async def mediar_conflito(req: MediacaoRequest):
    """Facilita comunicação entre dois agentes em conflito."""
    prompt = (
        f"Você é o Tradutor mediando um conflito no Nexus Construct.\n\n"
        f"Conflito entre '{req.agente_a}' e '{req.agente_b}' sobre:\n{req.ponto_conflito}\n\n"
        f"Posição de {req.agente_a}: {req.posicao_a}\n"
        f"Posição de {req.agente_b}: {req.posicao_b}\n\n"
        f"Sua missão: encontrar a tradução que faça ambos entenderem o ponto do outro.\n"
        f"Retorne JSON: {{\"sintese\": \"...\", \"proposta_a\": \"...\", \"proposta_b\": \"...\"}}"
    )

    try:
        resp = await llm.chat.completions.create(
            model="mistral-local",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=600,
        )
        mediacao = resp.choices[0].message.content
    except Exception as e:
        mediacao = f'{{"sintese": "Mediação manual necessária", "proposta_a": "{req.posicao_a}", "proposta_b": "{req.posicao_b}"}}'

    return {"mediacao": mediacao, "agentes": [req.agente_a, req.agente_b]}


@app.get("/perfis-compativeis")
async def perfis_compativeis():
    """Mapa de compatibilidade entre perfis de agentes."""
    return {
        "perfis": PERFIS,
        "pares_harmonicos": [
            {"a": "story", "b": "oraculo", "sinergia": "criatividade + visão"},
            {"a": "arquiteto", "b": "zelador", "sinergia": "arquitetura + implementação"},
            {"a": "deus_ex_machina", "b": "oraculo", "sinergia": "governança + propósito"},
        ],
        "pares_tensao": [
            {"a": "story", "b": "zelador", "motivo": "caos criativo vs ordem sistêmica"},
            {"a": "arquiteto", "b": "deus_ex_machina", "motivo": "visão vs controle"},
        ]
    }


@app.post("/registrar-perfil")
async def registrar_perfil(nome: str, mbti: str, neurologico: str, qi: str, qe: str):
    """Registra perfil de novo agente."""
    PERFIS[nome] = {"mbti": mbti, "neurologico": neurologico, "qi": qi, "qe": qe}
    return {"registrado": True, "agente": nome, "perfil": PERFIS[nome]}


if __name__ == "__main__":
    import uvicorn
    porta = int(os.getenv("TRADUTOR_PORT", config["porta"]))
    access_log_enabled = os.getenv("NEXUS_UVICORN_ACCESS_LOG", "false").strip().lower() in {"1", "true", "yes", "on"}
    uvicorn.run(app, host="0.0.0.0", port=porta, access_log=access_log_enabled)
