"""
API REST da Oráculo — FastAPI na porta 8101.
Fundadora 3: valida propósitos, prevê trajetórias, monitora alinhamento.
"""
import logging
import asyncio
import os
import sys
import time
import unicodedata
from copy import deepcopy
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from uuid import uuid4

import httpx
import yaml
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from qdrant_client import QdrantClient
from langfuse import Langfuse
from shared.disc import apply_task_to_disc, build_task_context, build_task_record

project_root = Path(__file__).parent.parent.parent.parent
load_dotenv(project_root / ".env")

sys.path.insert(0, str(Path(__file__).parent))

from cpf import CPF
from neuro import na5_memoria

logger = logging.getLogger("oraculo.api")
logger.setLevel(os.getenv("NEXUS_LOG_LEVEL", "INFO"))


class _DuplicateLogFilter(logging.Filter):
    """Suppress identical log records emitted in a short time window."""

    def __init__(self, window_seconds: float = 1.0) -> None:
        super().__init__()
        self.window_seconds = window_seconds
        self._seen: dict[tuple[int, str], float] = {}

    def filter(self, record: logging.LogRecord) -> bool:
        now = time.monotonic()
        rendered = record.getMessage()
        key = (record.levelno, rendered)
        previous = self._seen.get(key)
        self._seen[key] = now
        if previous is None:
            return True
        return (now - previous) > self.window_seconds


_dedup_filter = _DuplicateLogFilter(window_seconds=1.0)
if not logger.handlers:
    _handler = logging.StreamHandler(stream=sys.stdout)
    _handler.setFormatter(logging.Formatter("%(asctime)s [%(name)s] %(levelname)s: %(message)s"))
    _handler.addFilter(_dedup_filter)
    logger.addHandler(_handler)
else:
    for _handler in logger.handlers:
        _handler.addFilter(_dedup_filter)
logger.propagate = False
logger.setLevel(os.getenv("NEXUS_LOG_LEVEL", "INFO"))

_BOOT_ID = uuid4().hex[:8]


def _boot_tag() -> str:
    return f"boot={_BOOT_ID}"

dna: dict = {}
cpf_instance: CPF = None
qdrant_client: QdrantClient = None
disco_proposito: dict = {}
playbook_local: dict = {}
ultima_execucao: dict = {}
_tarefas_estado: dict[str, dict] = {}
_missoes_estado: dict[str, dict] = {}

DISC_PATH = Path(__file__).parent / "disc.yaml"
PLAYBOOK_PATH = Path(__file__).parent / "playbook_local.yaml"
TAREFAS_PATH = Path(__file__).parent / "tarefas_log.json"
FORCE_COGNITIVE_MODE = os.getenv("NEXUS_FORCE_COGNITIVE_MISSIONS", "true").strip().lower() in {"1", "true", "yes", "on"}


def _log_moldura(etapa: str, itens: list[str]) -> None:
    logger.info("┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓")
    logger.info(f"┃ {etapa}")
    for item in itens:
        logger.info(f"┃ {item}")
    logger.info("┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛")


def _default_disco() -> dict:
    return {
        "schema_version": "1.0",
        "agente": "oraculo",
        "classe": "founder",
        "dominio": "cosmology",
        "identidade": {
            "essencia": "Validadora de propósito, trajetória e alinhamento.",
            "tom": "Reflexivo, preciso e objetivo.",
        },
        "missao_primaria": {
            "descricao": "Validar propósito antes da criação e certificar prontidão operacional.",
            "responsabilidades": [
                "validar_proposito",
                "certificar_onboarding",
                "prever_trajetoria",
                "monitorar_alinhamento",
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


def _default_playbook() -> dict:
    return {
        "version": "1.0",
        "rotinas": {
            "deterministica": {
                "keywords": ["health", "status", "disc", "auditoria", "última execução", "ultima execucao"],
                "pipeline": "fast-path",
            },
            "cognitiva": {
                "keywords": ["validar", "propósito", "proposito", "prever", "trajetória", "trajetoria", "certificar"],
                "pipeline": "cpf-completo",
            },
            "ambigua": {
                "keywords": [],
                "pipeline": "cpf-completo",
            },
        },
    }


def _carregar_yaml_com_autoheal(path: Path, fallback: dict) -> dict:
    if not path.exists():
        path.write_text(yaml.safe_dump(fallback, allow_unicode=True, sort_keys=False), encoding="utf-8")
        return deepcopy(fallback)
    try:
        loaded = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        if not isinstance(loaded, dict):
            raise ValueError("YAML deve ser um objeto")
        return loaded
    except Exception as exc:
        logger.warning(f"[api] Auto-heal ativado para {path.name}: {exc}")
        path.write_text(yaml.safe_dump(fallback, allow_unicode=True, sort_keys=False), encoding="utf-8")
        return deepcopy(fallback)


def _classificar_missao(descricao: str) -> dict:
    if FORCE_COGNITIVE_MODE:
        return {
            "mission_class": "cognitiva",
            "llm_required": False,
            "confidence": 1.0,
            "reason_codes": ["feature_flag:nexus_force_cognitive_missions"],
        }

    texto = (descricao or "").strip().lower()
    if not texto:
        return {
            "mission_class": "ambigua",
            "llm_required": True,
            "confidence": 0.0,
            "reason_codes": ["empty_or_invalid_mission"],
        }

    deterministica = ["health", "status", "disc", "auditoria", "última execução", "ultima execucao"]
    cognitiva = ["validar", "proposito", "propósito", "prever", "trajetoria", "trajetória", "certificar"]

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

    texto = (descricao or "").lower()
    candidatos: list[str] = []
    for classe, dados in (playbook_local.get("rotinas", {}) or {}).items():
        keywords = dados.get("keywords", []) if isinstance(dados, dict) else []
        if any(keyword in texto for keyword in keywords):
            candidatos.append(classe)
    return candidatos[:3]


def _token_info(tokens: int) -> dict:
    local_mode = os.getenv("ORACULO_USE_OLLAMA_DIRECT", "true").strip().lower() in {"1", "true", "yes", "on"}
    origem = "ollama_local" if local_mode else "litellm_gateway"
    return {
        "tokens_total": int(tokens or 0),
        "origem": origem,
        "custo_estimado_usd": 0.0 if local_mode else None,
        "observacao": "Telemetria de uso; não representa custo financeiro no modo local.",
    }


def _token_breakdown(tokens: int) -> dict:
    total = int(tokens or 0)
    prompt = int(total * 0.7)
    completion = max(total - prompt, 0)
    return {
        "prompt_tokens": prompt,
        "completion_tokens": completion,
        "total_tokens": total,
    }


def _registrar_ultima_execucao(payload: dict) -> None:
    global ultima_execucao
    ultima_execucao = {
        **payload,
        "registrado_em": datetime.now().isoformat(),
    }
    logger.info(
        "[api] Última execução registrada: missao_id=%s status=%s",
        payload.get("missao_id", "-"),
        payload.get("status", "-"),
    )


def _carregar_tarefas() -> dict[str, dict]:
    if not TAREFAS_PATH.exists():
        return {}
    try:
        data = yaml.safe_load(TAREFAS_PATH.read_text(encoding="utf-8")) or {}
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _salvar_tarefas() -> None:
    try:
        TAREFAS_PATH.write_text(yaml.safe_dump(_tarefas_estado, allow_unicode=True, sort_keys=False), encoding="utf-8")
    except Exception as exc:
        logger.warning("[Oráculo] Falha ao salvar tarefas: %s", exc)


def _registrar_tarefa(task: dict) -> None:
    _tarefas_estado[task["task_id"]] = task
    _salvar_tarefas()


def _task_metrics() -> dict:
    total = len(_tarefas_estado)
    counts: dict[str, int] = {}
    for item in _tarefas_estado.values():
        status = str(item.get("status", "unknown"))
        counts[status] = counts.get(status, 0) + 1
    return {"total": total, "by_status": counts}


async def _atualizar_disc_work(task_context: dict, status: str, blockers: list[str] | None = None) -> None:
    global disco_proposito
    atualizado = apply_task_to_disc(
        disco_proposito,
        task_context=task_context,
        role="reviewer",
        status=status,
        blockers=blockers,
        next_checkpoint="mission_update",
        default_report_to="flynn",
        default_max_parallel_tasks=3,
        default_escalation_targets=["flynn", "delphus"],
    )
    disco_proposito = atualizado
    await asyncio.to_thread(
        DISC_PATH.write_text,
        yaml.safe_dump(disco_proposito, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    global dna, cpf_instance, qdrant_client, disco_proposito, playbook_local, _tarefas_estado

    _log_moldura(
        "🟢 Oráculo inicializando",
        [
            f"🔖 {_boot_tag()}",
            "✅ Carregando DNA",
            "✅ Sincronizando Disco de propósito",
            "✅ Carregando playbook local",
            "✅ Iniciando CPF e memória",
        ],
    )
    logger.info("=============================================================")
    logger.info("🟦 NEXUS AGENT INICIALIZANDO: oraculo")
    logger.info("=============================================================")

    dna_path = Path(__file__).parent / "dna.yaml"
    with open(dna_path, "r", encoding="utf-8") as f:
        dna = yaml.safe_load(f)
    logger.info(f"[api] DNA carregado: {dna['name']}")

    disco_proposito = _carregar_yaml_com_autoheal(DISC_PATH, _default_disco())
    _tarefas_estado = _carregar_tarefas()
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
    logger.info("[system.init] ✓ DNA Lab: Calibrado (cosmologia_nucleo)")
    logger.info("[system.init] ✓ Disco: Mapeado (%s)", DISC_PATH.as_posix())
    logger.info("[system.init] ✓ Qdrant: Conectado")
    logger.info("[system.init] ✓ CPF: Runtime ativo")
    _log_moldura(
        "✅ Oráculo pronta",
        [
            f"🔖 {_boot_tag()}",
            "🔹 API online em :8101",
            "🔹 Disco de propósito ativo",
            "🔹 Playbook local carregado",
            "🔹 Runtime local groundado",
        ],
    )
    logger.info("=============================================================")
    logger.info("🟦 AGENTE ATIVO E VIGILANTE")
    logger.info("=============================================================")

    yield

    _log_moldura("🛑 Oráculo encerrando", [f"🔖 {_boot_tag()}", "✅ Flush de contexto concluído", "✅ Encerramento limpo"])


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


class CertificarOnboardingRequest(BaseModel):
    agente: str
    fases_concluidas: list[str] = []
    buddy_ativo: bool = False
    buddy_nome: str = ""
    contexto: str = ""


def _inferir_aprovacao(resposta: str) -> bool:
    """Infere aprovação a partir do texto retornado pelo CPF da Oráculo."""
    texto = (resposta or "").lower()
    sinais_positivos = (
        "aprovado: true",
        "aprovado:true",
        "aprovado = true",
        "recomendo aprovação",
        "aprovado",
    )
    sinais_negativos = (
        "aprovado: false",
        "aprovado:false",
        "aprovado = false",
        "não aprovado",
        "nao aprovado",
        "reprovado",
    )

    if any(token in texto for token in sinais_negativos):
        return False
    if any(token in texto for token in sinais_positivos):
        return True
    return False


def _validacao_proposito_deterministica(req: "ValidarPropositoRequest", motivo: str) -> dict:
    """Retorna uma validação objetiva quando o CPF estiver lento/indisponível."""
    proposito = (req.proposito or "").strip()
    contexto = (req.contexto or "").strip()
    palavras = [token for token in proposito.split() if token]

    claro = len(proposito) >= 12 and len(palavras) >= 2
    necessario = bool(contexto) or any(
        termo in proposito.lower()
        for termo in ["integridade", "validação", "validacao", "observabilidade", "monitoramento", "teste"]
    )

    aprovado = claro and necessario
    if not claro:
        justificativa = "Propósito curto ou genérico; faltam foco e especificidade operacional."
    elif not necessario:
        justificativa = "Propósito claro, mas sem evidência de necessidade imediata para a civilização."
    else:
        justificativa = "Propósito claro e com necessidade operacional imediata identificada."

    return {
        "aprovado": aprovado,
        "agente": req.nome,
        "avaliacao": "Validação determinística aplicada devido a indisponibilidade temporária do CPF.",
        "justificativa": justificativa,
        "modo_validacao": "deterministico_fallback",
        "motivo_fallback": motivo,
        "timestamp": datetime.now().isoformat(),
    }


def _extrair_justificativa(resposta: str) -> str:
    """Extrai justificativa textual curta para resposta contratual de validação."""
    texto = (resposta or "").strip()
    if not texto:
        return "Sem justificativa retornada pela Oráculo."
    linhas = [linha.strip(" -") for linha in texto.splitlines() if linha.strip()]
    return linhas[0] if linhas else texto


def _normalizar_texto(valor: str) -> str:
    base = unicodedata.normalize("NFKD", valor or "")
    sem_acento = "".join(ch for ch in base if not unicodedata.combining(ch))
    return sem_acento.strip().lower()


def _detectar_fases_faltantes(fases_concluidas: list[str]) -> list[str]:
    fases = [_normalizar_texto(item) for item in fases_concluidas]
    obrigatorias = {
        "Nascimento": "nascimento",
        "Despertar": "despertar",
        "Treinamento": "treinamento",
        "Teste Smith": "smith",
        "Certificação": "certific",
    }

    faltantes: list[str] = []
    for nome_fase, token in obrigatorias.items():
        if not any(token in fase for fase in fases):
            faltantes.append(nome_fase)
    return faltantes


@app.get("/health")
async def health():
    return {
        "status": "vivo",
        "agente": "oraculo",
        "tipo": "cosmologia",
        "timestamp": datetime.now().isoformat(),
    }


@app.get("/disc")
async def ver_disco():
    """Retorna o Disco de propósito operacional da Oráculo."""
    if not disco_proposito:
        raise HTTPException(status_code=404, detail="Disco de propósito indisponível.")
    return JSONResponse(disco_proposito)


@app.get("/ultima-execucao")
async def obter_ultima_execucao():
    """Retorna auditoria compacta da última execução de missão."""
    if not ultima_execucao:
        raise HTTPException(status_code=404, detail="Nenhuma execução registrada.")
    payload = {**ultima_execucao, "task_metrics": _task_metrics()}
    return JSONResponse(payload)


@app.get("/tarefas/{task_id}")
async def obter_tarefa(task_id: str):
    """Retorna tarefa correlacionada por task_id para auditoria direta."""
    task = _tarefas_estado.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail=f"Tarefa {task_id} não encontrada.")
    return JSONResponse(task)


@app.get("/tarefas")
async def listar_tarefas(limit: int = 20):
    """Lista tarefas recentes para auditoria operacional."""
    limit = max(1, min(limit, 200))
    tarefas = list(_tarefas_estado.values())
    tarefas.sort(key=lambda item: item.get("updated_at", ""), reverse=True)
    return JSONResponse({
        "total": len(tarefas),
        "task_metrics": _task_metrics(),
        "items": tarefas[:limit],
    })


@app.get("/missao/{missao_id}")
async def obter_missao(missao_id: str):
    estado = _missoes_estado.get(missao_id)
    if not estado:
        raise HTTPException(status_code=404, detail=f"Missão {missao_id} não encontrada.")
    return JSONResponse({"missao_id": missao_id, **estado})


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

    timeout_seconds = float(os.getenv("ORACULO_VALIDAR_PROPOSITO_TIMEOUT_SECONDS", "20"))

    try:
        resultado = await asyncio.wait_for(cpf_instance.executar(missao), timeout=timeout_seconds)
        resposta = resultado.get("resposta", "")
        aprovado = _inferir_aprovacao(resposta)
        justificativa = _extrair_justificativa(resposta)

        return JSONResponse({
            "aprovado": aprovado,
            "agente": req.nome,
            "avaliacao": resposta,
            "justificativa": justificativa,
            "modo_validacao": "cpf",
            "timestamp": datetime.now().isoformat(),
        })
    except asyncio.TimeoutError:
        logger.info(
            "[Oráculo] Timeout na validação de propósito via CPF (%.1fs). Fallback determinístico aplicado.",
            timeout_seconds,
        )
        return JSONResponse(_validacao_proposito_deterministica(req, "cpf_timeout"))
    except Exception as e:
        logger.warning(f"[Oráculo] Falha na validação via CPF. Aplicando fallback determinístico: {e}")
        return JSONResponse(_validacao_proposito_deterministica(req, "cpf_exception"))


@app.post("/certificar-onboarding")
async def certificar_onboarding(req: CertificarOnboardingRequest):
    """Certifica graduação de onboarding conforme protocolo oficial (5/5 + buddy ativo)."""
    faltas = _detectar_fases_faltantes(req.fases_concluidas)
    pendencias: list[str] = []
    if faltas:
        pendencias.append(f"Fases pendentes: {', '.join(faltas)}")
    if not req.buddy_ativo:
        pendencias.append("Buddy inativo")

    aprovado = len(pendencias) == 0
    parecer = ""
    if aprovado:
        missao = (
            f"CERTIFICAÇÃO DE ONBOARDING:\n"
            f"Agente: {req.agente}\n"
            f"Fases concluídas: {', '.join(req.fases_concluidas)}\n"
            f"Buddy: {req.buddy_nome or 'ativo'}\n"
            f"Contexto: {req.contexto}\n\n"
            f"Confirme a liberação oficial para operação no Mundo com justificativa curta."
        )
        try:
            resultado = await cpf_instance.executar(missao)
            parecer = resultado.get("resposta", "")
        except Exception as exc:
            logger.warning(f"[Oráculo] Falha ao gerar parecer de certificação: {exc}")
            parecer = "Critérios objetivos atendidos. Liberação recomendada."
    else:
        parecer = "Certificação bloqueada até cumprir critérios obrigatórios."

    return JSONResponse({
        "agente": req.agente,
        "aprovado": aprovado,
        "status": "graduado" if aprovado else "pendente",
        "criterios": {
            "fases_obrigatorias": 5,
            "fases_concluidas_informadas": len(req.fases_concluidas),
            "buddy_ativo": req.buddy_ativo,
        },
        "pendencias": pendencias,
        "parecer": parecer,
        "timestamp": datetime.now().isoformat(),
    })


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
                "avaliacao": r.payload.get("resposta", ""),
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

    missao_id = f"OR-{uuid4().hex[:8].upper()}"
    task_context = build_task_context(
        mission_id=missao_id,
        requested_by=body.get("requested_by", "flynn"),
        owned_by=body.get("owned_by", "oraculo"),
        incoming_task_id=body.get("task_id"),
        incoming_parent_task_id=body.get("parent_task_id"),
        incoming_root_task_id=body.get("root_task_id"),
    )
    task_record = build_task_record(
        task_context=task_context,
        title=f"Missão Oráculo {missao_id}",
        description=descricao,
        status="in_progress",
        priority="media",
        current_role="reviewer",
        acceptance_criteria=["parecer da missão registrado"],
        evidence=[{"type": "log", "reference": f"missao:{missao_id}"}],
        summary="Missão iniciada",
        status_note="in_progress",
        next_action="avaliar missão conforme playbook",
    )
    _registrar_tarefa(task_record)
    await _atualizar_disc_work(task_context, "in_progress")
    inicio = time.perf_counter()
    classificacao = _classificar_missao(descricao)
    workflow_candidates = _workflow_candidates(descricao)
    pipeline = "fast-path" if classificacao["mission_class"] == "deterministica" else "cpf-completo"

    logger.info("=============================================================")
    logger.info("🚀 INICIO DA MISSAO")
    logger.info("=============================================================")
    logger.info("[API-Oraculo] [TRACE] api_id=%s", missao_id)
    logger.info(
        "[API-Oraculo] [REQ] api_id=%s task_id=%s parent_task_id=%s classe=%s pipeline=%s prioridade=%s missao=\"%s\"",
        missao_id,
        task_context.get("task_id", "-"),
        task_context.get("parent_task_id", "-"),
        classificacao["mission_class"],
        pipeline,
        body.get("prioridade", "n/a"),
        " ".join((descricao or "").split())[:240],
    )
    logger.info("[MISSION.TEXT] MISSAO_INTEGRAL_BEGIN")
    for linha in descricao.splitlines() or [descricao]:
        logger.info(linha)
    logger.info("[MISSION.TEXT] MISSAO_INTEGRAL_END")

    async def _executar() -> dict:
        resposta = ""
        tokens_cpf = 0
        try:
            if classificacao["mission_class"] == "deterministica":
                pipeline_local = "fast-path"
                descricao_lower = descricao.lower()
                if "health" in descricao_lower or "status" in descricao_lower:
                    health_payload = await health()
                    resposta_local = f"Fast-path operacional: {health_payload['status']} | agente={health_payload['agente']}"
                elif "disc" in descricao_lower:
                    identidade = (disco_proposito.get("identidade") or {}).get("essencia", "")
                    resposta_local = f"Fast-path operacional: Disco de propósito ativo. Essência: {identidade}"
                elif "última execução" in descricao_lower or "ultima execucao" in descricao_lower:
                    if ultima_execucao:
                        resposta_local = f"Fast-path operacional: última execução status={ultima_execucao.get('status', 'desconhecido')}"
                    else:
                        resposta_local = "Fast-path operacional: nenhuma execução anterior registrada."
                else:
                    resposta_local = "Fast-path operacional concluído com sucesso."
            else:
                pipeline_local = "cpf-completo"
                timeout_seconds = float(os.getenv("ORACULO_MISSAO_TIMEOUT_SECONDS", "120"))
                try:
                    resultado = await asyncio.wait_for(cpf_instance.executar(descricao), timeout=timeout_seconds)
                    resposta_local = resultado.get("resposta", "")
                    tokens_cpf = int(resultado.get("tokens_cpf", 0) or 0)
                except asyncio.TimeoutError:
                    pipeline_local = "cpf-timeout-fallback"
                    resposta_local = (
                        "Fallback determinístico: CPF excedeu o tempo limite de missão; "
                        "execução concluída com resposta operacional segura."
                    )
                    tokens_cpf = 0

            tempo_total_ms = int((time.perf_counter() - inicio) * 1000)
            payload = {
                "missao_id": missao_id,
                "status": "sucesso",
                "pipeline": pipeline_local,
                "resposta": resposta_local,
                "tempo_total_ms": tempo_total_ms,
                "tokens_info": _token_info(tokens_cpf),
                "tokens_breakdown": _token_breakdown(tokens_cpf),
                "classificacao": classificacao,
                "workflow_candidates": workflow_candidates,
                "timestamp": datetime.now().isoformat(),
                "task_context": task_context,
            }
            _registrar_ultima_execucao(payload)
            task_record_done = build_task_record(
                task_context=task_context,
                title=f"Missão Oráculo {missao_id}",
                description=descricao,
                status="completed",
                priority="media",
                current_role="reviewer",
                acceptance_criteria=["parecer da missão registrado"],
                evidence=[{"type": "log", "reference": f"missao:{missao_id}"}],
                summary="Missão concluída",
                status_note="completed",
                next_action="aguardar próxima missão",
            )
            _registrar_tarefa(task_record_done)
            await _atualizar_disc_work(task_context, "completed")
            logger.info(
                "[API-Oraculo] [DONE] api_id=%s task_id=%s parent_task_id=%s pipeline=%s tempo_ms=%s tokens=%s resposta=\"%s\"",
                missao_id,
                task_context.get("task_id", "-"),
                task_context.get("parent_task_id", "-"),
                pipeline_local,
                tempo_total_ms,
                tokens_cpf,
                " ".join((resposta_local or "").split())[:120],
            )
            _missoes_estado[missao_id] = {
                "status": "concluida",
                "finished_at": datetime.now().isoformat(),
                "resultado": payload,
            }
            return payload
        except Exception as e:
            tempo_total_ms = int((time.perf_counter() - inicio) * 1000)
            erro_payload = {
                "missao_id": missao_id,
                "status": "erro",
                "pipeline": pipeline,
                "erro": str(e),
                "tempo_total_ms": tempo_total_ms,
                "classificacao": classificacao,
                "workflow_candidates": workflow_candidates,
                "task_context": task_context,
            }
            _registrar_ultima_execucao(erro_payload)
            task_record_blocked = build_task_record(
                task_context=task_context,
                title=f"Missão Oráculo {missao_id}",
                description=descricao,
                status="blocked",
                priority="media",
                current_role="reviewer",
                acceptance_criteria=["erro da missão registrado"],
                evidence=[{"type": "log", "reference": f"missao:{missao_id}"}],
                summary="Missão bloqueada por erro",
                status_note="blocked",
                blocker_reason=str(e),
                next_action="reanalisar validação e contexto",
            )
            _registrar_tarefa(task_record_blocked)
            await _atualizar_disc_work(task_context, "blocked", blockers=[str(e)])
            _missoes_estado[missao_id] = {
                "status": "falha",
                "finished_at": datetime.now().isoformat(),
                "erro": str(e),
            }
            logger.error(
                "[API-Oraculo] [DONE] api_id=%s task_id=%s parent_task_id=%s pipeline=%s tempo_ms=%s erro=%s",
                missao_id,
                task_context.get("task_id", "-"),
                task_context.get("parent_task_id", "-"),
                pipeline,
                tempo_total_ms,
                e,
            )
            raise

    executar_async = bool(body.get("executar_async", False))
    _missoes_estado[missao_id] = {
        "status": "na_fila" if executar_async else "em_execucao",
        "created_at": datetime.now().isoformat(),
        "task_context": task_context,
    }

    if executar_async:
        async def _worker() -> None:
            _missoes_estado[missao_id] = {
                **_missoes_estado.get(missao_id, {}),
                "status": "em_execucao",
                "started_at": datetime.now().isoformat(),
            }
            try:
                # Isola missões cognitivas potencialmente bloqueantes do loop principal.
                await asyncio.to_thread(lambda: asyncio.run(_executar()))
            except Exception:
                pass
            finally:
                logger.info("=============================================================")
                logger.info("🏁 FIM DA MISSAO")
                logger.info("=============================================================")
                logger.info("[API-Oraculo] [TRACE] api_id=%s", missao_id)

        asyncio.create_task(_worker())
        logger.info(
            "[API-Oraculo] [DONE] api_id=%s task_id=%s parent_task_id=%s pipeline=%s tempo_ms=%s status=%s",
            missao_id,
            task_context.get("task_id", "-"),
            task_context.get("parent_task_id", "-"),
            pipeline,
            0,
            "enfileirada",
        )
        logger.info("=============================================================")
        logger.info("🏁 FIM DA MISSAO")
        logger.info("=============================================================")
        logger.info("[API-Oraculo] [TRACE] api_id=%s", missao_id)
        return JSONResponse(
            {
                "status": "enfileirada",
                "modo_execucao": "async",
                "missao_id": missao_id,
                "consulta": f"/missao/{missao_id}",
                "task_context": task_context,
            },
            status_code=202,
        )

    try:
        payload_sync = await _executar()
        logger.info("=============================================================")
        logger.info("🏁 FIM DA MISSAO")
        logger.info("=============================================================")
        logger.info("[API-Oraculo] [TRACE] api_id=%s", missao_id)
        return JSONResponse(payload_sync)
    except Exception as e:
        logger.info("=============================================================")
        logger.info("🏁 FIM DA MISSAO")
        logger.info("=============================================================")
        logger.info("[API-Oraculo] [TRACE] api_id=%s", missao_id)
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    access_log_enabled = os.getenv("NEXUS_UVICORN_ACCESS_LOG", "false").strip().lower() in {"1", "true", "yes", "on"}
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("ORACULO_PORT", "8101")), access_log=access_log_enabled)
