"""API REST de Story — FastAPI na porta 8001."""
import logging
import os
import sys
import unicodedata
from copy import deepcopy
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Optional
from uuid import uuid4

import yaml
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from langfuse import Langfuse
from pydantic import BaseModel
from qdrant_client import QdrantClient

project_root = Path(__file__).parent.parent.parent
load_dotenv(project_root / ".env")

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
logger.setLevel(os.getenv("NEXUS_LOG_LEVEL", "INFO"))
if not logger.handlers:
    _handler = logging.StreamHandler()
    _handler.setFormatter(logging.Formatter("%(asctime)s [%(name)s] %(levelname)s: %(message)s"))
    logger.addHandler(_handler)

dna: dict[str, Any] = {}
cpf_instance: CPF | None = None
qdrant_client: QdrantClient | None = None
disco_proposito: dict[str, Any] = {}
playbook_local: dict[str, Any] = {}
ultima_execucao: dict[str, Any] = {}

DISC_PATH = Path(__file__).parent / "disc.yaml"
PLAYBOOK_PATH = Path(__file__).parent / "playbook_local.yaml"
FORCE_COGNITIVE_MODE = os.getenv("NEXUS_FORCE_COGNITIVE_MISSIONS", "true").strip().lower() in {"1", "true", "yes", "on"}


def _log_moldura(etapa: str, itens: list[str]) -> None:
    logger.info("┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓")
    logger.info(f"┃ {etapa}")
    for item in itens:
        logger.info(f"┃ {item}")
    logger.info("┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛")


def _default_disc() -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        "agente": "story",
        "classe": "person",
        "dominio": "world",
        "identidade": {
            "essencia": "Criadora de conteúdo da civilização Nexus.",
            "tom": "Criativo, direto e acionável.",
        },
        "missao_primaria": {
            "descricao": "Transformar missão em conteúdo útil e publicável.",
            "responsabilidades": [
                "classificar_missao",
                "executar_fastpath_quando_possivel",
                "gerar_resposta_objetiva",
                "registrar_telemetria",
            ],
        },
        "runtime": {
            "preferencia": "ollama_direto",
            "baseline_modelo_local": "qwen2.5:7b",
        },
        "observabilidade": {
            "telemetria_minima": [
                "tempo_total_ms",
                "tokens_info",
                "tokens_breakdown",
                "classificacao",
                "workflow_candidates",
            ]
        },
    }


def _default_playbook() -> dict[str, Any]:
    return {
        "version": "1.0",
        "rotinas": {
            "deterministica": {
                "keywords": ["health", "status", "disc", "dna", "ultima execucao", "última execução"],
                "pipeline": "fast-path",
            },
            "cognitiva": {
                "keywords": ["roteiro", "copy", "campanha", "conteudo", "conteúdo", "narrativa"],
                "pipeline": "cpf-completo",
            },
            "ambigua": {
                "keywords": [],
                "pipeline": "cpf-completo",
            },
        },
    }


def _carregar_yaml_com_autoheal(path: Path, fallback: dict[str, Any]) -> dict[str, Any]:
    if not path.exists():
        path.write_text(yaml.safe_dump(fallback, allow_unicode=True, sort_keys=False), encoding="utf-8")
        return deepcopy(fallback)
    try:
        loaded = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        if not isinstance(loaded, dict):
            raise ValueError("YAML deve ser um objeto")
        return loaded
    except Exception as exc:
        logger.warning("[api] Auto-heal ativado para %s: %s", path.name, exc)
        path.write_text(yaml.safe_dump(fallback, allow_unicode=True, sort_keys=False), encoding="utf-8")
        return deepcopy(fallback)
def _normalize(texto: str) -> str:
    return "".join(
        char for char in unicodedata.normalize("NFD", (texto or "").lower()) if unicodedata.category(char) != "Mn"
    )


def _classificar_missao(descricao: str) -> dict[str, Any]:
    if FORCE_COGNITIVE_MODE:
        return {
            "mission_class": "cognitiva",
            "llm_required": False,
            "confidence": 1.0,
            "reason_codes": ["feature_flag:nexus_force_cognitive_missions"],
        }

    texto = _normalize(descricao.strip())
    if not texto:
        return {
            "mission_class": "ambigua",
            "llm_required": True,
            "confidence": 0.0,
            "reason_codes": ["empty_or_invalid_mission"],
        }
    deterministica = ["health", "status", "disc", "dna", "ultima execucao", "ultima-execucao"]
    cognitiva = ["roteiro", "copy", "campanha", "conteudo", "narrativa", "storytelling", "rebranding"]
    if any(token in texto for token in deterministica):
        return {
            "mission_class": "deterministica",
            "llm_required": False,
            "confidence": 0.93,
            "reason_codes": ["keyword_operacional"],
        }
    if any(token in texto for token in cognitiva):
        return {
            "mission_class": "cognitiva",
            "llm_required": False,
            "confidence": 0.82,
            "reason_codes": ["keyword_cognitiva"],
        }
    return {
        "mission_class": "ambigua",
        "llm_required": True,
        "confidence": 0.51,
        "reason_codes": ["fallback_ambigua"],
    }


def _workflow_candidates(descricao: str) -> list[str]:
    if FORCE_COGNITIVE_MODE:
        return []

    texto = _normalize(descricao)
    candidatos: list[str] = []
    for classe, dados in (playbook_local.get("rotinas", {}) or {}).items():
        if not isinstance(dados, dict):
            continue
        keywords = dados.get("keywords", [])
        if any(_normalize(str(keyword)) in texto for keyword in keywords):
            candidatos.append(classe)
    return candidatos[:3]


def _token_info(tokens: int) -> dict[str, Any]:
    local_mode = os.getenv("STORY_USE_OLLAMA_DIRECT", "true").strip().lower() in {"1", "true", "yes", "on"}
    origem = "ollama_local" if local_mode else "litellm_gateway"
    return {
        "tokens_total": int(tokens or 0),
        "origem": origem,
        "custo_estimado_usd": 0.0 if local_mode else None,
        "observacao": "Telemetria de uso; não representa custo financeiro no modo local.",
    }


def _token_breakdown(tokens: int) -> dict[str, int]:
    total = int(tokens or 0)
    prompt = int(total * 0.7)
    completion = max(total - prompt, 0)
    return {
        "prompt_tokens": prompt,
        "completion_tokens": completion,
        "total_tokens": total,
    }


def _registrar_ultima_execucao(payload: dict[str, Any]) -> None:
    global ultima_execucao
    ultima_execucao = {
        **payload,
        "registrado_em": datetime.now().isoformat(),
    }


def _resumo_missao(texto: str, max_chars: int = 120) -> str:
    resumo = " ".join((texto or "").split())
    if len(resumo) <= max_chars:
        return resumo
    return f"{resumo[:max_chars - 3]}..."


def _log_missao_inicio(api_id: str) -> None:
    logger.info("=============================================================")
    logger.info("🚀 INICIO DA MISSAO")
    logger.info("=============================================================")
    logger.info("[API-Story] [TRACE] api_id=%s", api_id)


def _log_missao_fim(api_id: str) -> None:
    logger.info("=============================================================")
    logger.info("🏁 FIM DA MISSAO")
    logger.info("=============================================================")
    logger.info("[API-Story] [TRACE] api_id=%s", api_id)


def _resposta_fastpath(descricao: str) -> str:
    texto = _normalize(descricao)
    if "health" in texto or "status" in texto:
        return "Story está viva e operacional."
    if "disc" in texto:
        return "Disco de propósito disponível em /disc."
    if "dna" in texto:
        return "DNA disponível em /dna."
    if "ultima execucao" in texto or "ultima-execucao" in texto:
        return "Auditoria disponível em /ultima-execucao."
    return "Missão determinística concluída via fast-path operacional."


@asynccontextmanager
async def lifespan(app: FastAPI):
    global dna, cpf_instance, qdrant_client, disco_proposito, playbook_local

    _log_moldura(
        "🟢 Story inicializando",
        [
            "✅ Carregando DNA",
            "✅ Sincronizando Disco de propósito",
            "✅ Carregando playbook local",
            "✅ Iniciando CPF e memória",
        ],
    )
    logger.info("=============================================================")
    logger.info("🟦 NEXUS AGENT INICIALIZANDO: story")
    logger.info("=============================================================")

    dna_path = Path(__file__).parent / "dna.yaml"
    with open(dna_path, "r", encoding="utf-8") as f:
        dna = yaml.safe_load(f)

    disco_proposito = _carregar_yaml_com_autoheal(DISC_PATH, _default_disc())
    playbook_local = _carregar_yaml_com_autoheal(PLAYBOOK_PATH, _default_playbook())

    qdrant_host = os.getenv("QDRANT_HOST", "http://localhost:6333")
    qdrant_client = QdrantClient(url=qdrant_host, timeout=10)
    na5_memoria.ensure_collection(qdrant_client)

    langfuse = None
    pk = os.getenv("LANGFUSE_PUBLIC_KEY", "")
    sk = os.getenv("LANGFUSE_SECRET_KEY", "")
    host = os.getenv("LANGFUSE_HOST", "http://nexus-langfuse:3000")
    if pk and sk:
        langfuse = Langfuse(public_key=pk, secret_key=sk, host=host)
        logger.info("[system.init] ✓ Langfuse tracing ativo (%s)", host)
    else:
        logger.warning("[system.init] ⚠ Langfuse sem chaves - tracing desabilitado")

    cpf_instance = CPF(dna, qdrant_client, langfuse)
    logger.info("[system.init] ✓ DNA Lab: Calibrado (pessoa)")
    logger.info("[system.init] ✓ Disco: Mapeado (%s)", DISC_PATH.as_posix())
    logger.info("[system.init] ✓ Qdrant: Conectado")
    logger.info("[system.init] ✓ CPF: Runtime ativo")

    _log_moldura(
        "✅ Story pronta",
        [
            f"📌 Encarnacao={dna.get('encarnacao_atual', 1)}",
            f"📈 Legado={dna.get('legado_score', 0.0)}",
            "🧭 Runtime local priorizado",
        ],
    )
    logger.info("=============================================================")
    logger.info("🟦 AGENTE ATIVO E VIGILANTE")
    logger.info("=============================================================")

    yield

    _log_moldura("🛑 Story desligando", ["✅ Flush de observabilidade", "✅ Encerramento limpo"])
    if langfuse:
        langfuse.flush()


app = FastAPI(
    title="Story — Nexus Construct",
    description="Agente criadora de conteúdo da civilização Nexus.",
    version="1.0.0",
    lifespan=lifespan,
)


class MissaoRequest(BaseModel):
    descricao: Optional[str] = None
    missao: Optional[str] = None
    prioridade: Optional[str] = None

    def texto_missao(self) -> str:
        return (self.descricao or self.missao or "").strip()


@app.get("/health")
async def health() -> dict[str, Any]:
    return {
        "status": "vivo",
        "agente": dna.get("name", "story"),
        "encarnacao": dna.get("encarnacao_atual", 1),
        "ciclos_restantes": dna.get("ciclos_restantes", 1000),
        "ciclos_totais": dna.get("ciclos_totais", 1000),
        "legado_score": dna.get("legado_score", 0.0),
        "timestamp": datetime.now().isoformat(),
    }


@app.get("/disc")
async def disc() -> dict[str, Any]:
    return disco_proposito


@app.get("/ultima-execucao")
async def get_ultima_execucao() -> dict[str, Any]:
    return {
        "status": "ok",
        "agente": "story",
        "ultima_execucao": ultima_execucao,
    }


@app.post("/missao")
async def receber_missao(req: MissaoRequest):
    missao = req.texto_missao()
    if not missao or len(missao) < 3:
        raise HTTPException(status_code=400, detail="Missão inválida.")

    missao_id = uuid4().hex[:12]
    tempo_inicio = datetime.now()
    classificacao = _classificar_missao(missao)
    workflow_candidates = _workflow_candidates(missao)
    mission_class = classificacao.get("mission_class", "ambigua")
    pipeline = "fast-path" if mission_class == "deterministica" else "cpf-completo"
    _log_missao_inicio(missao_id)
    logger.info(
        "[API-Story] [REQ] api_id=%s classe=%s pipeline=%s prioridade=%s missao=\"%s\"",
        missao_id,
        mission_class,
        pipeline,
        req.prioridade or "n/a",
        " ".join((missao or "").split())[:240],
    )
    logger.info("[MISSION.TEXT] MISSAO_INTEGRAL_BEGIN")
    for linha in missao.splitlines() or [missao]:
        logger.info(linha)
    logger.info("[MISSION.TEXT] MISSAO_INTEGRAL_END")

    if mission_class == "deterministica":
        resposta = _resposta_fastpath(missao)
        tempo_total_ms = int((datetime.now() - tempo_inicio).total_seconds() * 1000)
        payload = {
            "status": "sucesso",
            "missao_id": missao_id,
            "pipeline": pipeline,
            "classificacao": classificacao,
            "workflow_candidates": workflow_candidates,
            "resposta": resposta,
            "tokens_info": _token_info(0),
            "tokens_breakdown": _token_breakdown(0),
            "tempo_total_ms": tempo_total_ms,
            "ciclos_consumidos": 0,
            "ciclos_restantes": dna.get("ciclos_restantes", 1000),
            "legado_score": dna.get("legado_score", 0.0),
        }
        logger.info(
            "[API-Story] [DONE] api_id=%s pipeline=%s tempo_ms=%s tokens=%s resposta=\"%s\"",
            missao_id,
            pipeline,
            tempo_total_ms,
            0,
            _resumo_missao(resposta),
        )
        _registrar_ultima_execucao(payload)
        _log_missao_fim(missao_id)
        return JSONResponse(payload)

    try:
        if cpf_instance is None:
            raise RuntimeError("CPF não inicializado")
        resultado = await cpf_instance.executar(
            missao,
            api_id=missao_id,
            mission_class=mission_class,
            pipeline=pipeline,
        )
    except Exception as exc:
        logger.error("[api] Erro ao executar missão %s: %s", missao_id, exc)
        raise HTTPException(status_code=500, detail=str(exc))

    tempo_total_ms = int((datetime.now() - tempo_inicio).total_seconds() * 1000)
    ciclos_consumidos = int(resultado.get("ciclos_consumidos", 12))
    dna["ciclos_restantes"] = max(0, int(dna.get("ciclos_restantes", 1000)) - ciclos_consumidos)
    dna["legado_score"] = round(float(dna.get("legado_score", 0.0)) + float(resultado.get("legado_delta", 0.0)), 4)

    dna_path = Path(__file__).parent / "dna.yaml"
    with open(dna_path, "w", encoding="utf-8") as f:
        yaml.dump(dna, f, allow_unicode=True, default_flow_style=False)

    tokens_total = int(resultado.get("tokens_cpf", 0))
    payload = {
        "status": "sucesso",
        "missao_id": missao_id,
        "pipeline": pipeline,
        "classificacao": classificacao,
        "workflow_candidates": workflow_candidates,
        "resposta": resultado.get("resposta", ""),
        "ciclos_consumidos": ciclos_consumidos,
        "ciclos_restantes": dna.get("ciclos_restantes"),
        "neuro_ativos": resultado.get("na_ativos", []),
        "tokens_cpf": tokens_total,
        "tokens_info": _token_info(tokens_total),
        "tokens_breakdown": _token_breakdown(tokens_total),
        "tempo_total_ms": tempo_total_ms,
        "legado_score": dna.get("legado_score", 0.0),
        "modo_defensivo": bool(resultado.get("modo_defensivo", False)),
    }
    logger.info(
        "[API-Story] [DONE] api_id=%s pipeline=%s tempo_ms=%s tokens=%s nas=%s cpf_id=%s",
        missao_id,
        pipeline,
        tempo_total_ms,
        tokens_total,
        ",".join(payload.get("neuro_ativos", [])) if payload.get("neuro_ativos") else "nenhum",
        resultado.get("cpf_id", "n/a"),
    )
    _registrar_ultima_execucao(payload)
    _log_missao_fim(missao_id)
    return JSONResponse(payload)


@app.get("/dna")
async def retornar_dna() -> dict[str, Any]:
    return dna


@app.get("/akashico")
async def consultar_akashico(query: str):
    if not query:
        raise HTTPException(status_code=400, detail="Query necessária.")
    try:
        if qdrant_client is None:
            raise RuntimeError("Qdrant não inicializado")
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
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


if __name__ == "__main__":
    import uvicorn

    access_log_enabled = os.getenv("NEXUS_UVICORN_ACCESS_LOG", "false").strip().lower() in {"1", "true", "yes", "on"}
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("STORY_PORT", "8001")), access_log=access_log_enabled)
