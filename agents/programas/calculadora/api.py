"""
API REST de calculadora — FastAPI na porta 8201.
Executar operações matemáticas de soma, subtração, multiplicação e divisão.
"""
import logging
import os
import re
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
        format="[%(name)s] %(levelname)s: %(message)s",
        stream=sys.stdout,
    )

# Keep mission logs useful by reducing infrastructure noise at INFO level.
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
logging.getLogger("uvicorn.access").setLevel(logging.WARNING)

logger = logging.getLogger("calculadora.api")
logger.propagate = True

dna: dict[str, Any] = {}
cpf_instance: CPF | None = None
qdrant_client: QdrantClient | None = None
disco_proposito: dict[str, Any] = {}
playbook_local: dict[str, Any] = {}
ultima_execucao: dict[str, Any] = {}
log_template_runtime: dict[str, Any] = {}

DISC_PATH = Path(__file__).parent / "disc.yaml"
PLAYBOOK_PATH = Path(__file__).parent / "playbook_local.yaml"
FORCE_COGNITIVE_MODE = os.getenv("NEXUS_FORCE_COGNITIVE_MISSIONS", "true").strip().lower() in {"1", "true", "yes", "on"}
LOG_TEMPLATE_PATH = Path(__file__).parent / "log_template.yaml"
LOG_TEMPLATE_VOLUME_RELATIVE = Path("nexus") / "log_templates" / "calculadora.yaml"


def _log_moldura(etapa: str, itens: list[str]) -> None:
    logger.info("=============================================================")
    logger.info(etapa)
    logger.info("-------------------------------------------------------------")
    for item in itens:
        logger.info(item)
    logger.info("=============================================================")


def _default_disc() -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        "agente": "calculadora",
        "classe": "program",
        "dominio": "system",
        "identidade": {
            "essencia": "Executar operações matemáticas de soma, subtração, multiplicação e divisão.",
            "tom": "Objetivo e colaborativo.",
        },
        "missao_primaria": {
            "descricao": "Executar operações matemáticas de soma, subtração, multiplicação e divisão.",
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
                "keywords": ["missao", "missão", "planejar", "estrategia", "estratégia"],
                "pipeline": "cpf-completo",
            },
            "ambigua": {
                "keywords": [],
                "pipeline": "cpf-completo",
            },
        },
    }


def _default_log_template() -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        "template_id": "nexus-log-unified-v1",
        "agent_name": "calculadora",
        "solicitante_label": "Solicitante",
        "verbose_mode": {
            "enabled_by_default": False,
            "env_var": "NEXUS_VERBOSE_MODE",
            "description": "Quando true, expõe buffers integrais de entrada e saída por neurônio.",
        },
        "startup_template": {
            "lines": [
                "🟦 NEXUS AGENT INICIALIZANDO: [AGENT_NAME]",
                "[system.init] ⏳ Sincronizando com a vontade de [Solicitante]...",
                "[system.init] ✓ CPF: Modelo [CPF_MODEL_LEVEL] ativo via Gateway",
                "🟦 AGENTE ATIVO E VIGILANTE",
            ]
        },
        "mission_cycle_template": {
            "etapa_a_recepcao": [
                "[📩] Missão Recebida [ID: NX-ID-TIMESTAMP]",
                "[agente.api] ➜ Fonte: [[Solicitante] | Motor de Demanda | SOURCE_AGENT_ID]",
                "[agente.api] ➜ Comando de [Solicitante] (INTEGRAL):",
                "\"[MISSAO_INTEGRAL]\"",
                "[agente.api] ➜ Contexto Akáshico: [N] fragmentos recuperados do Qdrant.",
            ],
            "etapa_b_pipeline": [
                "[NA1-CPF] ➜ ANALISANDO ESTRATÉGIA",
                "[NA2-Técnico] ➜ PROCESSANDO CONHECIMENTO",
                "[NA3-Intuitivo] ➜ BUSCANDO PADRÕES NO EGREGOR",
                "[NA4-Emocional] ➜ AJUSTANDO RESSONÂNCIA (QE)",
                "[NA5-Memória] ➜ ATUALIZANDO REGISTRO AKÁSHICO",
                "[NA6-Executor] ➜ PREPARANDO AÇÃO FINAL",
            ],
            "etapa_c_fechamento": [
                "[CPF-Calculadora] ✅ Resposta Final (INTEGRAL)",
                "[✅] Missão [ID] concluída com sucesso para [Solicitante].",
            ],
        },
    }


def _normalizar_log_template(template_payload: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(template_payload, dict) or not template_payload:
        return _default_log_template()

    normalized = dict(template_payload)
    if "agent_name" not in normalized and "agente" in normalized:
        normalized["agent_name"] = normalized.get("agente")
    if "agent_layer" not in normalized and "camada" in normalized:
        normalized["agent_layer"] = normalized.get("camada")

    startup = normalized.get("startup")
    if "startup_template" not in normalized and isinstance(startup, dict):
        lines = startup.get("lines")
        if not isinstance(lines, list):
            texto = str(startup.get("text") or "")
            lines = texto.splitlines() if texto else []
        normalized["startup_template"] = {
            "title": startup.get("title", ""),
            "lines": lines,
        }

    missao = normalized.get("missao")
    if "mission_cycle_template" not in normalized and isinstance(missao, dict):
        def _to_lines(value: Any) -> list[str]:
            if isinstance(value, list):
                return [str(item) for item in value]
            if isinstance(value, str):
                return value.splitlines()
            return []

        etapa_b = missao.get("etapa_b_pipeline")
        if etapa_b is None:
            etapa_b = missao.get("etapa_b_pipeline_verbose")

        normalized["mission_cycle_template"] = {
            "etapa_a_recepcao": _to_lines(missao.get("etapa_a_recepcao")),
            "etapa_b_pipeline": _to_lines(etapa_b),
            "etapa_c_fechamento": _to_lines(missao.get("etapa_c_fechamento")),
        }

    return normalized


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


def _persistir_template_log_no_volume(template_payload: dict[str, Any]) -> Optional[Path]:
    vault_root = os.getenv("OBSIDIAN_VAULT_PATH", "/vault").strip()
    if not vault_root:
        return None

    try:
        template_payload = _normalizar_log_template(template_payload)
        destino = Path(vault_root) / LOG_TEMPLATE_VOLUME_RELATIVE
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(
            yaml.safe_dump(template_payload, allow_unicode=True, sort_keys=False),
            encoding="utf-8",
        )
        return destino
    except Exception as exc:
        logger.warning("[api] Falha ao persistir log_template no volume: %s", exc)
        return None


def _render_startup_template_lines(template_payload: dict[str, Any], dna_payload: dict[str, Any]) -> list[str]:
    startup_template = template_payload.get("startup_template") if isinstance(template_payload, dict) else None
    if not isinstance(startup_template, dict):
        return []

    raw_lines = startup_template.get("lines")
    if not isinstance(raw_lines, list):
        return []

    agent_name = str(dna_payload.get("name", "calculadora"))
    house = str(dna_payload.get("casa", "programas"))
    profile = f"QI:{dna_payload.get('qi_nivel', 'n/a')} | QE:{dna_payload.get('qe_nivel', 'n/a')}"
    cpf_model = str(dna_payload.get("cpf_modelo_inicial") or "n/a")
    ciclos_restantes = str(dna_payload.get("ciclos_restantes", "n/a"))
    ciclos_totais = str(dna_payload.get("ciclos_totais", "n/a"))
    proposito = str(dna_payload.get("proposito", "n/a"))
    solicitante = str(template_payload.get("solicitante_label", "Solicitante"))
    civ_version = os.getenv("NEXUS_CIV_VERSION", "n/a")

    substitutions = {
        "[AGENT_NAME]": agent_name,
        "[NOME_DO_AGENTE]": agent_name,
        "[Solicitante]": solicitante,
        "[AGENT_HOUSE]": house,
        "[CASA]": house,
        "[AGENT_PROFILE]": profile,
        "[PERFIL_NEURO]": profile,
        "[AGENT_ID]": agent_name,
        "[CPF_MODEL_LEVEL]": cpf_model,
        "[NÍVEL_ATUAL]": cpf_model,
        "[VALOR]": ciclos_restantes,
        "[TOTAL]": ciclos_totais,
        "[CIV_VERSION]": civ_version,
        "[X]": "0",
        "[O propósito fundamental extraído do dna.yaml é exibido aqui na íntegra,": proposito,
        "preservando toda a profundidade definida pelo Arquiteto]": "",
    }

    rendered_lines: list[str] = []
    for raw in raw_lines:
        line = str(raw)
        for key, value in substitutions.items():
            line = line.replace(key, value)
        rendered_lines.append(line)

    return rendered_lines


def _normalize(texto: str) -> str:
    return "".join(
        char for char in unicodedata.normalize("NFD", (texto or "").lower()) if unicodedata.category(char) != "Mn"
    )


def _extrair_operacoes_matematicas(descricao: str) -> list[tuple[str, float, str, float]]:
    texto = _normalize(descricao).replace(",", ".")
    operacoes: list[tuple[str, float, str, float]] = []
    padrao = re.compile(r"(-?\d+(?:\.\d+)?)\s*([+\-*/x])\s*(-?\d+(?:\.\d+)?)")

    for match in padrao.finditer(texto):
        esquerdo = float(match.group(1))
        operador = "*" if match.group(2) == "x" else match.group(2)
        direito = float(match.group(3))
        operacoes.append((match.group(0), esquerdo, operador, direito))

    return operacoes


def _formatar_numero(valor: float) -> str:
    if valor.is_integer():
        return str(int(valor))
    texto = f"{valor:.10f}".rstrip("0").rstrip(".")
    return texto or "0"


def _avaliar_operacoes_matematicas(descricao: str) -> list[str]:
    resultados: list[str] = []
    for expressao, esquerdo, operador, direito in _extrair_operacoes_matematicas(descricao):
        if operador == "+":
            resultado = esquerdo + direito
        elif operador == "-":
            resultado = esquerdo - direito
        elif operador == "*":
            resultado = esquerdo * direito
        elif operador == "/":
            if direito == 0:
                resultados.append(f"{expressao} = indefinido (divisao por zero)")
                continue
            resultado = esquerdo / direito
        else:
            continue

        resultados.append(f"{expressao} = {_formatar_numero(resultado)}")

    return resultados


def _classificar_missao(descricao: str) -> dict[str, Any]:
    if FORCE_COGNITIVE_MODE:
        return {
            "mission_class": "cognitiva",
            "llm_required": False,
            "confidence": 1.0,
            "reason_codes": ["feature_flag:nexus_force_cognitive_missions"],
        }

    texto = _normalize((descricao or "").strip())
    if not texto:
        return {
            "mission_class": "ambigua",
            "llm_required": True,
            "confidence": 0.0,
            "reason_codes": ["empty_or_invalid_mission"],
        }
    if _extrair_operacoes_matematicas(texto):
        return {
            "mission_class": "deterministica",
            "llm_required": False,
            "confidence": 0.98,
            "reason_codes": ["expressao_matematica"],
        }
    deterministica = ["health", "status", "disc", "dna", "ultima execucao", "ultima-execucao"]
    cognitiva = ["missao", "planejar", "estrategia", "executar", "analisar", "criar"]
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
    local_mode = os.getenv("CALCULADORA_USE_OLLAMA_DIRECT", "true").strip().lower() in {"1", "true", "yes", "on"}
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


def _slug(valor: str) -> str:
    base = _normalize(valor or "")
    return re.sub(r"[^a-z0-9_-]+", "-", base).strip("-") or "desconhecido"


def _resolver_contexto_solicitante() -> dict[str, str]:
    bruto = os.getenv("NEXUS_SOURCE_AGENT_ID") or os.getenv("SOURCE_AGENT_ID") or "demiurgo-manual"
    solicitante_id = _slug(bruto)

    solicitante_tipo = "agente"
    if solicitante_id in {"flynn", "avatar-flynn"} or solicitante_id.startswith("avatar-"):
        solicitante_tipo = "avatar"
    elif solicitante_id.startswith("founder-") or solicitante_id in {"zelador", "arquiteto", "oraculo", "deus_ex_machina"}:
        solicitante_tipo = "fundador"
    elif solicitante_id.startswith("program-") or solicitante_id in {"contador", "cronista", "arbitro", "tradutor", "pesquisador"}:
        solicitante_tipo = "programa"
    elif solicitante_id.startswith("person-") or solicitante_id.startswith("genysis-"):
        solicitante_tipo = "pessoa"
    elif solicitante_id in {"demiurgo", "manual", "demiurgo-manual"}:
        solicitante_tipo = "operador"

    solicitante_canal = _slug(os.getenv("NEXUS_SOURCE_CHANNEL", "http"))
    solicitante_request_id = _slug(os.getenv("NEXUS_SOURCE_REQUEST_ID", "n/a"))
    solicitante_label = f"{solicitante_tipo}:{solicitante_id}"
    return {
        "id": solicitante_id,
        "tipo": solicitante_tipo,
        "canal": solicitante_canal,
        "request_id": solicitante_request_id,
        "label": solicitante_label,
    }


def _log_missao_inicio(api_id: str, solicitante: dict[str, str]) -> None:
    logger.info("=============================================================")
    logger.info("🚀 INICIO DA MISSAO")
    logger.info("=============================================================")
    logger.info("[API-Calculadora] [TRACE] api_id=%s", api_id)


def _log_missao_fim(api_id: str) -> None:
    logger.info("=============================================================")
    logger.info("🏁 FIM DA MISSAO")
    logger.info("=============================================================")
    logger.info("[API-Calculadora] [TRACE] api_id=%s", api_id)


def _resposta_fastpath(descricao: str) -> str:
    texto = _normalize(descricao)
    operacoes = _avaliar_operacoes_matematicas(descricao)
    if operacoes:
        if len(operacoes) == 1:
            return operacoes[0]
        return "\n".join(operacoes)
    if "health" in texto or "status" in texto:
        return "calculadora está vivo e operacional."
    if "disc" in texto:
        return "Disco de propósito disponível em /disc."
    if "dna" in texto:
        return "DNA disponível em /dna."
    if "ultima execucao" in texto or "ultima-execucao" in texto:
        return "Auditoria disponível em /ultima-execucao."
    return "Missão determinística concluída via fast-path operacional."


@asynccontextmanager
async def lifespan(app: FastAPI):
    global dna, cpf_instance, qdrant_client, disco_proposito, playbook_local, log_template_runtime

    _log_moldura(
        "🟢 calculadora inicializando",
        [
            "✅ Carregando DNA",
            "✅ Sincronizando Disco de propósito",
            "✅ Carregando playbook local",
            "✅ Iniciando CPF e memória",
        ],
    )

    dna_path = Path(__file__).parent / "dna.yaml"
    with open(dna_path, "r", encoding="utf-8") as f:
        dna = yaml.safe_load(f)

    disco_proposito = _carregar_yaml_com_autoheal(DISC_PATH, _default_disc())
    playbook_local = _carregar_yaml_com_autoheal(PLAYBOOK_PATH, _default_playbook())
    log_template_runtime = _normalizar_log_template(
        _carregar_yaml_com_autoheal(LOG_TEMPLATE_PATH, _default_log_template())
    )
    volume_template_path = _persistir_template_log_no_volume(log_template_runtime)

    for startup_line in _render_startup_template_lines(log_template_runtime, dna):
        logger.info(startup_line)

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

    cpf_instance = CPF(dna, qdrant_client, langfuse, log_template_runtime)
    _log_moldura(
        "✅ calculadora pronto",
        [
            "📌 Runtime local priorizado",
            "📈 Telemetria operacional ativa",
            f"🧭 Template de log: {LOG_TEMPLATE_PATH.name}",
            f"💾 Template no volume: {volume_template_path or 'indisponível'}",
        ],
    )

    yield

    _log_moldura("🛑 calculadora desligando", ["✅ Flush de observabilidade", "✅ Encerramento limpo"])


app = FastAPI(
    title="calculadora — Nexus Construct",
    description="Executar operações matemáticas de soma, subtração, multiplicação e divisão.",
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
async def health():
    return {
        "status": "vivo",
        "agente": dna.get("name", "calculadora"),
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
        "agente": "calculadora",
        "ultima_execucao": ultima_execucao,
    }


@app.post("/fila/limpar")
async def limpar_fila(somente_criacao: bool = True) -> dict[str, Any]:
    """Contrato padrão de limpeza de fila para programas sem fila pendente."""

    escopo = "criacao_agente" if somente_criacao else "todas"
    return {
        "status": "ok",
        "escopo": escopo,
        "removidas": 0,
        "fila_restante": 0,
        "message": "Programa sem fila interna de missões pendentes.",
        "timestamp": datetime.now().isoformat(),
    }


@app.post("/missao")
async def receber_missao(req: MissaoRequest):
    descricao = req.texto_missao()
    if not descricao or len(descricao.strip()) < 3:
        raise HTTPException(status_code=400, detail="Missão inválida.")

    missao_id = uuid4().hex[:12]
    tempo_inicio = datetime.now()
    classificacao = _classificar_missao(descricao)
    workflow_candidates = _workflow_candidates(descricao)
    mission_class = classificacao.get("mission_class", "ambigua")
    pipeline = "fast-path" if mission_class == "deterministica" else "cpf-completo"
    solicitante = _resolver_contexto_solicitante()

    _log_missao_inicio(missao_id, solicitante)

    logger.info(
        "[API-Calculadora] [REQ] api_id=%s classe=%s pipeline=%s prioridade=%s missao=\"%s\"",
        missao_id,
        mission_class,
        pipeline,
        (req.prioridade or "n/a"),
        " ".join((descricao or "").split())[:240],
    )
    logger.info("[MISSION.TEXT] MISSAO_INTEGRAL_BEGIN")
    for linha in descricao.splitlines() or [descricao]:
        logger.info(linha)
    logger.info("[MISSION.TEXT] MISSAO_INTEGRAL_END")

    if mission_class == "deterministica":
        tempo_total_ms = int((datetime.now() - tempo_inicio).total_seconds() * 1000)
        resposta_fastpath = _resposta_fastpath(descricao)
        payload = {
            "status": "sucesso",
            "missao_id": missao_id,
            "pipeline": pipeline,
            "classificacao": classificacao,
            "workflow_candidates": workflow_candidates,
            "resposta": resposta_fastpath,
            "tokens_info": _token_info(0),
            "tokens_breakdown": _token_breakdown(0),
            "tempo_total_ms": tempo_total_ms,
            "ciclos_consumidos": 0,
            "ciclos_restantes": dna.get("ciclos_restantes", 1000),
            "legado_score": dna.get("legado_score", 0.0),
        }
        logger.info(
            "[API-Calculadora] [DONE] api_id=%s pipeline=%s tempo_ms=%s tokens=%s resposta=\"%s\"",
            missao_id,
            pipeline,
            tempo_total_ms,
            0,
            _resumo_missao(resposta_fastpath),
        )
        _registrar_ultima_execucao(payload)
        _log_missao_fim(missao_id)
        return JSONResponse(payload)

    try:
        if cpf_instance is None:
            raise RuntimeError("CPF não inicializado")
        resultado = await cpf_instance.executar(
            descricao,
            mission_class=mission_class,
            deterministic_fast_mode=False,
            api_id=missao_id,
            pipeline=pipeline,
            solicitante_id=solicitante.get("id", "n/a"),
            solicitante_tipo=solicitante.get("tipo", "n/a"),
            solicitante_canal=solicitante.get("canal", "n/a"),
            solicitante_request_id=solicitante.get("request_id", "n/a"),
        )
    except Exception as e:
        logger.error(f"Erro ao executar missão: {e}")
        raise HTTPException(status_code=500, detail=str(e))

    tempo_total_ms = int((datetime.now() - tempo_inicio).total_seconds() * 1000)

    # Atualizar ciclos apenas para Pessoas Agentes (ciclos_totais não-null)
    if dna.get("ciclos_totais") is not None:
        ciclos_consumidos = resultado.get("ciclos_consumidos", 12)
        dna["ciclos_restantes"] = max(0, dna.get("ciclos_restantes", 1000) - ciclos_consumidos)
        dna["legado_score"] = round(dna.get("legado_score", 0.0) + resultado.get("legado_delta", 0.0), 4)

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
        "ciclos_consumidos": resultado.get("ciclos_consumidos", 0),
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
        "[API-Calculadora] [DONE] api_id=%s pipeline=%s tempo_ms=%s tokens=%s nas=%s cpf_id=%s",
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
async def retornar_dna():
    return dna


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8201, access_log=False)