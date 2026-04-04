"""
Pesquisador — Programa de Sistema (porta 9006)
Olhos externos: pesquisa, valida fatos e mapeia tendências.
"""
import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx
import yaml
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from openai import AsyncOpenAI

from shared.disc import ensure_program_disc, install_program_continuity_middleware, load_yaml_disc

if not logging.getLogger().handlers:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [pesquisador] %(levelname)s: %(message)s")
logger = logging.getLogger(__name__)
logger.propagate = False

CONFIG_PATH = Path(__file__).parent / "config.yaml"
config = yaml.safe_load(CONFIG_PATH.read_text())
DISC_PATH = Path(__file__).with_name("disc.yaml")
DISC_DATA: dict[str, Any] = load_yaml_disc(DISC_PATH)

app = FastAPI(title="Pesquisador", description=config["proposito"], version="1.0.0")
install_program_continuity_middleware(app, name=config["name"], disc=DISC_DATA, logger_obj=logger)

LITELLM_URL = os.getenv("NEXUS_LITELLM_URL", os.getenv("LITELLM_URL", "http://host.docker.internal:11434"))
LITELLM_KEY = os.getenv("LITELLM_MASTER_KEY", "")
QDRANT_HOST = os.getenv("QDRANT_HOST", "http://qdrant:6333")

llm = AsyncOpenAI(base_url=f"{LITELLM_URL}/v1", api_key=LITELLM_KEY)

pesquisas: list[dict] = []


class PesquisaRequest(BaseModel):
    query: str
    contexto: str = ""
    fontes: list[str] = ["egregor", "obsidian"]  # futuro: "web"
    max_resultados: int = 5


class ValidacaoRequest(BaseModel):
    afirmacao: str
    contexto: str = ""


class TendenciasRequest(BaseModel):
    areas: list[str] = ["ia", "agentes", "automacao"]
    periodo: str = "ultima_semana"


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
        logger.warning("[Disc] pesquisador bootstrap falhou: %s", exc)


@app.get("/metricas")
async def metricas():
    return {
        "programa": "pesquisador",
        "pesquisas_realizadas": len(pesquisas),
        "fontes_ativas": ["egregor_qdrant", "obsidian"],
        "status": "operacional",
    }


@app.post("/pesquisar")
async def pesquisar(req: PesquisaRequest):
    """Busca informação no Egregor (Qdrant) e/ou Obsidian."""
    resultados = []

    # Busca no Egregor (Qdrant)
    if "egregor" in req.fontes:
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                # Embedding simples via LiteLLM
                embed_resp = await client.post(
                    f"{LITELLM_URL}/v1/embeddings",
                    headers={"Authorization": f"Bearer {LITELLM_KEY}"},
                    json={"model": "nomic-embed-text", "input": req.query}
                )
                if embed_resp.status_code == 200:
                    vector = embed_resp.json()["data"][0]["embedding"]
                    search_resp = await client.post(
                        f"{QDRANT_HOST}/collections/egregor_coletivo/points/search",
                        json={"vector": vector, "limit": req.max_resultados, "with_payload": True}
                    )
                    if search_resp.status_code == 200:
                        hits = search_resp.json().get("result", [])
                        for hit in hits:
                            resultados.append({
                                "fonte": "egregor",
                                "score": hit.get("score", 0),
                                "conteudo": hit.get("payload", {}).get("content", ""),
                            })
        except Exception as e:
            logger.warning(f"Erro ao buscar no Egregor: {e}")

    # Síntese com LLM
    if resultados:
        contexto_str = "\n".join([f"- {r['conteudo'][:300]}" for r in resultados])
        prompt = (
            f"Você é o Pesquisador do Nexus Construct.\n"
            f"Query: {req.query}\n"
            f"Contexto adicional: {req.contexto}\n\n"
            f"Fragmentos encontrados:\n{contexto_str}\n\n"
            f"Sintetize uma resposta clara e objetiva."
        )
    else:
        prompt = (
            f"Você é o Pesquisador do Nexus Construct.\n"
            f"Responda com seu conhecimento interno sobre: {req.query}\n"
            f"Contexto: {req.contexto}\n"
            f"Seja objetivo e preciso."
        )

    try:
        resp = await llm.chat.completions.create(
            model="mistral-local",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=600,
        )
        sintese = resp.choices[0].message.content
    except Exception as e:
        sintese = f"Pesquisa falhou: {e}. Fragmentos brutos disponíveis."

    pesquisa = {
        "id": len(pesquisas) + 1,
        "timestamp": datetime.utcnow().isoformat(),
        "query": req.query,
        "fragmentos_encontrados": len(resultados),
    }
    pesquisas.append(pesquisa)

    return {
        "query": req.query,
        "sintese": sintese,
        "fragmentos": resultados,
        "pesquisa_id": pesquisa["id"],
    }


@app.post("/validar-fato")
async def validar_fato(req: ValidacaoRequest):
    """Verifica se uma afirmação é verdadeira com base no conhecimento disponível."""
    prompt = (
        f"Você é o Pesquisador verificador de fatos do Nexus Construct.\n"
        f"Afirmação a validar: '{req.afirmacao}'\n"
        f"Contexto: {req.contexto}\n\n"
        f"Analise criticamente e retorne JSON:\n"
        f"{{\"valido\": true/false/null, \"confianca\": 0-1, \"justificativa\": \"...\", \"ressalvas\": []}}\n"
        f"null = não é possível determinar com as informações disponíveis."
    )

    try:
        resp = await llm.chat.completions.create(
            model="mistral-local",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=400,
        )
        validacao = resp.choices[0].message.content
    except Exception as e:
        validacao = '{"valido": null, "confianca": 0, "justificativa": "LLM indisponível", "ressalvas": []}'

    return {"afirmacao": req.afirmacao, "validacao": validacao}


@app.get("/tendencias")
async def tendencias(areas: str = "ia,agentes,automacao"):
    """Retorna tendências nas áreas de interesse do sistema (knowledge cutoff do modelo)."""
    areas_list = [a.strip() for a in areas.split(",")]
    prompt = (
        f"Você é o Pesquisador do Nexus Construct mapeando tendências.\n"
        f"Áreas: {', '.join(areas_list)}\n\n"
        f"Liste as 3 tendências mais relevantes de cada área com:\n"
        f"- Descrição breve (1-2 linhas)\n"
        f"- Relevância para sistemas de agentes de IA\n"
        f"- Urgência: alta/media/baixa\n\n"
        f"Formato JSON: {{\"tendencias\": [{{\"area\": ..., \"titulo\": ..., \"descricao\": ..., \"urgencia\": ...}}]}}"
    )

    try:
        resp = await llm.chat.completions.create(
            model="mistral-local",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=800,
        )
        resultado = resp.choices[0].message.content
    except Exception as e:
        resultado = '{"tendencias": [], "erro": "LLM indisponível"}'

    return {"areas": areas_list, "resultado": resultado}


if __name__ == "__main__":
    import uvicorn
    porta = int(os.getenv("PESQUISADOR_PORT", config["porta"]))
    access_log_enabled = os.getenv("NEXUS_UVICORN_ACCESS_LOG", "false").strip().lower() in {"1", "true", "yes", "on"}
    uvicorn.run(app, host="0.0.0.0", port=porta, access_log=access_log_enabled)
