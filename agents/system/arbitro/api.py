"""
Árbitro — Programa de Sistema (porta 9004)
Juiz imparcial: avalia missões, julga torneios de LLMs, calcula Legado Score.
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
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [arbitro] %(levelname)s: %(message)s")
logger = logging.getLogger(__name__)
logger.propagate = False

CONFIG_PATH = Path(__file__).parent / "config.yaml"
config = yaml.safe_load(CONFIG_PATH.read_text())
DISC_PATH = Path(__file__).with_name("disc.yaml")
DISC_DATA: dict[str, Any] = load_yaml_disc(DISC_PATH)

app = FastAPI(title="Árbitro", description=config["proposito"], version="1.0.0")
install_program_continuity_middleware(app, name=config["name"], disc=DISC_DATA, logger_obj=logger)

LITELLM_URL = os.getenv("NEXUS_LITELLM_URL", os.getenv("LITELLM_URL", "http://host.docker.internal:11434"))
LITELLM_KEY = os.getenv("LITELLM_MASTER_KEY", "")

llm = AsyncOpenAI(base_url=f"{LITELLM_URL}/v1", api_key=LITELLM_KEY)

RUBRICA = config.get("rubrica", {
    "alinhamento_dna": 40,
    "manutencao_personalidade": 30,
    "elegancia_solucao": 20,
    "custo_tokens": 10,
})

julgamentos: list[dict] = []


class TorneioRequest(BaseModel):
    agente: str
    nivel: int
    resultados: list[dict]  # [{modelo, respostas: [{challenge, resposta}]}]


class MissaoAvaliacaoRequest(BaseModel):
    agente: str
    missao: str
    resposta: str
    dna_proposito: str
    tokens_usados: int = 0


class LegadoRequest(BaseModel):
    agente: str
    sinapses: int = 0
    padroes_egregor: int = 0
    agentes_mentorados: int = 0
    missoes_alto_risco: int = 0
    erros_ferteis: int = 0
    missoes_evitadas: int = 0
    ciclos_modo_seguro: int = 0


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
        logger.warning("[Disc] arbitro bootstrap falhou: %s", exc)


@app.get("/metricas")
async def metricas():
    return {
        "programa": "arbitro",
        "julgamentos_realizados": len(julgamentos),
        "status": "operacional",
    }


@app.post("/julgar")
async def julgar_torneio(req: TorneioRequest):
    """Julga torneio de LLMs e retorna o modelo vencedor."""
    if not req.resultados:
        raise HTTPException(400, "Nenhum resultado para julgar")

    prompt_partes = [
        f"Você é o Árbitro do Nexus Construct. Julgue qual modelo LLM melhor serviu o agente '{req.agente}'.\n",
        f"Rubrica de julgamento (soma = 100%):\n",
    ]
    for criterio, peso in RUBRICA.items():
        prompt_partes.append(f"  - {criterio}: {peso}%")

    prompt_partes.append(f"\nResultados por modelo:")
    for r in req.resultados:
        prompt_partes.append(f"\n### {r.get('modelo', 'desconhecido')}")
        for ch in r.get("respostas", []):
            prompt_partes.append(f"Challenge: {ch.get('challenge', '')[:200]}")
            prompt_partes.append(f"Resposta: {ch.get('resposta', '')[:300]}")

    prompt_partes.append("\nRetorne JSON: {\"vencedor\": \"modelo\", \"scores\": {...}, \"justificativa\": \"...\"}")

    try:
        resp = await llm.chat.completions.create(
            model="mistral-local",
            messages=[{"role": "user", "content": "\n".join(prompt_partes)}],
            max_tokens=500,
        )
        veredicto_raw = resp.choices[0].message.content
    except Exception as e:
        veredicto_raw = f'{{"vencedor": "{req.resultados[0].get("modelo", "unknown")}", "scores": {{}}, "justificativa": "LLM indisponível — primeiro candidato selecionado por padrão"}}'

    julgamento = {
        "id": len(julgamentos) + 1,
        "timestamp": datetime.utcnow().isoformat(),
        "tipo": "torneio",
        "agente": req.agente,
        "nivel": req.nivel,
        "veredicto": veredicto_raw,
    }
    julgamentos.append(julgamento)
    return {"julgamento_id": julgamento["id"], "veredicto": veredicto_raw}


@app.post("/avaliar-missao")
async def avaliar_missao(req: MissaoAvaliacaoRequest):
    """Avalia qualidade de uma missão completada."""
    prompt = (
        f"Avalie a missão do agente '{req.agente}' com propósito: '{req.dna_proposito}'\n\n"
        f"Missão: {req.missao}\n\nResposta dada:\n{req.resposta}\n\n"
        f"Tokens usados: {req.tokens_usados}\n\n"
        f"Rubrica: alinhamento_dna({RUBRICA['alinhamento_dna']}%) + "
        f"personalidade({RUBRICA['manutencao_personalidade']}%) + "
        f"elegancia({RUBRICA['elegancia_solucao']}%) + custo({RUBRICA['custo_tokens']}%)\n\n"
        f"Retorne JSON: {{\"score_total\": 0-100, \"scores_detalhados\": {{...}}, \"feedback\": \"...\"}}"
    )
    try:
        resp = await llm.chat.completions.create(
            model="mistral-local",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=400,
        )
        avaliacao = resp.choices[0].message.content
    except Exception as e:
        avaliacao = '{"score_total": 70, "scores_detalhados": {}, "feedback": "LLM indisponível"}'

    julgamento = {
        "id": len(julgamentos) + 1,
        "timestamp": datetime.utcnow().isoformat(),
        "tipo": "missao",
        "agente": req.agente,
        "avaliacao": avaliacao,
    }
    julgamentos.append(julgamento)
    return {"julgamento_id": julgamento["id"], "avaliacao": avaliacao}


@app.post("/legado")
async def calcular_legado(req: LegadoRequest):
    """Calcula Legado Score final de um agente."""
    score = 0.0
    score += req.sinapses * 0.10
    score += req.padroes_egregor * 0.15
    score += req.agentes_mentorados * 0.20
    score += req.missoes_alto_risco * 0.25
    score += req.erros_ferteis * 0.12
    score -= req.missoes_evitadas * 0.15
    score -= req.ciclos_modo_seguro * 0.05
    score = min(1.0, max(0.0, score))

    return {
        "agente": req.agente,
        "legado_score": round(score, 4),
        "breakdown": {
            "sinapses": req.sinapses * 0.10,
            "padroes_egregor": req.padroes_egregor * 0.15,
            "agentes_mentorados": req.agentes_mentorados * 0.20,
            "missoes_alto_risco": req.missoes_alto_risco * 0.25,
            "erros_ferteis": req.erros_ferteis * 0.12,
            "penalidade_covardia": -(req.missoes_evitadas * 0.15),
            "penalidade_estagnacao": -(req.ciclos_modo_seguro * 0.05),
        }
    }


@app.get("/historico-julgamentos")
async def historico_julgamentos(limit: int = 50):
    return {"julgamentos": julgamentos[-limit:], "total": len(julgamentos)}


if __name__ == "__main__":
    import uvicorn
    porta = int(os.getenv("ARBITRO_PORT", config["porta"]))
    access_log_enabled = os.getenv("NEXUS_UVICORN_ACCESS_LOG", "false").strip().lower() in {"1", "true", "yes", "on"}
    uvicorn.run(app, host="0.0.0.0", port=porta, access_log=access_log_enabled)
