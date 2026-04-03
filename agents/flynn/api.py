"""
API REST de Flynn — porta 8090 (API) + 8091 (Painel Delphus).
Clone Digital do Delphus. Construtor da Grid. Guardião do roadmap do Nexus.
Flynn gerencia seu próprio ciclo de consciência — não depende de agendador externo.
"""
import asyncio
import json
import logging
import os
import shlex
import sys
import time
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Optional

import uvicorn
import yaml
import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from qdrant_client import QdrantClient
from langfuse import Langfuse

project_root = Path(__file__).parent.parent.parent
load_dotenv(project_root / ".env")
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(Path(__file__).parent))

from cpf import CPF
from action_router import planear
from delegation import (
    criar_agente as delegar_criar_agente,
    delegar_para_arquiteto,
    delegar_para_dem,
    delegar_para_oraculo,
    delegar_para_zelador,
)
from host_exec import exec_enabled, executar_comando
from neuro import na5_memoria, na8_consciencia
import checkpoint as ckpt

# ── Logging verboso ────────────────────────────────────────────────────────────
logging.basicConfig(
    level=os.getenv("NEXUS_LOG_LEVEL", "DEBUG"),
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("flynn.api")

# ── Estado global ──────────────────────────────────────────────────────────────
dna: dict = {}
cpf_instance: CPF = None
qdrant_client: QdrantClient = None
_ciclo_task: Optional[asyncio.Task] = None
_pausar_ciclo: bool = False

# Estado em tempo real — lido pelo painel
_estado_atual: dict = {
    "na_ativos": [],
    "missao_atual": "",
    "em_execucao": False,
    "ultimo_ciclo": "",
    "infra_status": "desconhecida",
    "proxima_fase": "",
    "missoes": [],          # log das últimas missões
    "atividade_recente": [], # log verboso para o painel
    "checkpoint_disponivel": False,
    "checkpoint_missao": "",
}

_CONFIG_PATH = Path(__file__).parent / "ciclo_config.json"
_MISSOES_PATH = Path(__file__).parent / "missoes_log.json"
_DEFAULT_INTERVAL = 1800
_ZELADOR_CACHE_TTL = int(os.getenv("FLYNN_ZELADOR_CACHE_TTL", "15"))
_zelador_cache_payload: dict = {}
_zelador_cache_ts: float = 0.0


def _ler_config() -> dict:
    if _CONFIG_PATH.exists():
        try:
            return json.loads(_CONFIG_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"interval_seconds": _DEFAULT_INTERVAL, "enabled": True}


def _salvar_config(cfg: dict) -> None:
    _CONFIG_PATH.write_text(json.dumps(cfg, indent=2), encoding="utf-8")


def _carregar_missoes() -> list:
    """Carrega missões persistidas do disco para sobreviver a restarts."""
    if _MISSOES_PATH.exists():
        try:
            return json.loads(_MISSOES_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return []


def _salvar_missoes() -> None:
    """Persiste as últimas missões em disco."""
    try:
        # Salva sem na_outputs (muito grande) — só dados do painel
        snapshot = []
        for m in _estado_atual.get("missoes", [])[:20]:
            snapshot.append({k: v for k, v in m.items() if k != "na_outputs"})
        _MISSOES_PATH.write_text(json.dumps(snapshot, indent=2, ensure_ascii=False), encoding="utf-8")
    except Exception as e:
        logger.warning(f"[Flynn] Erro ao salvar missões: {e}")


def _log_atividade(msg: str) -> None:
    """Registra no estado em tempo real para o painel ver."""
    ts = datetime.now().strftime("%H:%M:%S")
    entry = {"ts": ts, "msg": msg}
    _estado_atual["atividade_recente"].insert(0, entry)
    _estado_atual["atividade_recente"] = _estado_atual["atividade_recente"][:20]
    logger.info(f"[Flynn] {msg}")


def _registrar_missao(
    missao_id: str,
    missao: str,
    status: str,
    obs: str = "",
    resposta: str = "",
    na_ativos: list = None,
    na_outputs: dict = None,
    tokens: int = 0,
) -> None:
    """Mantém log das últimas missões para o painel — com dados completos para modal."""
    entry = {
        "id": missao_id,
        "missao": missao,           # sem truncar — modal precisa do texto completo
        "status": status,
        "obs": obs,
        "resposta": resposta,
        "na_ativos": na_ativos or [],
        "na_outputs": na_outputs or {},
        "tokens": tokens,
        "nas": (na_ativos or []),   # compatibilidade com painel (coluna NAs)
        "timestamp": datetime.now().isoformat(),
    }
    for i, m in enumerate(_estado_atual["missoes"]):
        if m["id"] == missao_id:
            # Preserva dados existentes se novo status não trouxer resposta ainda
            if not resposta:
                entry["resposta"] = m.get("resposta", "")
                entry["na_ativos"] = m.get("na_ativos", [])
                entry["na_outputs"] = m.get("na_outputs", {})
                entry["tokens"] = m.get("tokens", 0)
            _estado_atual["missoes"][i] = entry
            return
    _estado_atual["missoes"].insert(0, entry)
    _estado_atual["missoes"] = _estado_atual["missoes"][:20]


def _agentes_ativos_from_payload(payload: dict) -> set[str]:
    """Extrai nomes de agentes com status up do payload /agentes do Zelador."""
    agentes = payload.get("agentes", {}) if isinstance(payload, dict) else {}
    if not isinstance(agentes, dict):
        return set()
    ativos: set[str] = set()
    for nome, info in agentes.items():
        if isinstance(info, dict) and info.get("status") == "up":
            ativos.add(str(nome).lower())
    return ativos


def _agentes_online_from_payload(payload: dict) -> int:
    """Extrai contagem de agentes vivos do payload /agentes do Zelador."""
    if not isinstance(payload, dict):
        return 0
    vivos = payload.get("agentes_vivos")
    if isinstance(vivos, int):
        return vivos
    return len(_agentes_ativos_from_payload(payload))


async def _get_zelador_agentes_cached() -> dict:
    """Obtém /agentes do Zelador com cache local de curto prazo."""
    global _zelador_cache_payload, _zelador_cache_ts

    agora = time.monotonic()
    if _zelador_cache_payload and (agora - _zelador_cache_ts) < _ZELADOR_CACHE_TTL:
        return _zelador_cache_payload

    async with httpx.AsyncClient(timeout=2.0) as c:
        r = await c.get("http://nexus-zelador:9002/agentes")
        payload = r.json() if r.status_code == 200 else {}

    if isinstance(payload, dict):
        _zelador_cache_payload = payload
        _zelador_cache_ts = time.monotonic()
        return payload
    return {}


# ── Loop de consciência autônomo ───────────────────────────────────────────────
async def _loop_consciencia():
    logger.info("🔵 [Flynn] Loop de consciência autônomo iniciado.")
    while True:
        cfg = _ler_config()
        interval = cfg.get("interval_seconds", _DEFAULT_INTERVAL)
        enabled = cfg.get("enabled", True)

        logger.debug(f"[Flynn] Aguardando próximo ciclo em {interval}s ({interval//60}min)...")
        await asyncio.sleep(interval)

        if not enabled or _pausar_ciclo:
            logger.info("[Flynn] Ciclo desabilitado/pausado — pulando.")
            continue

        logger.info(f"[Flynn] ⏰ Despertando para ciclo autônomo (intervalo={interval}s).")
        _log_atividade("Ciclo autônomo iniciado.")
        try:
            prompt = (
                "Execute seu ciclo de consciência autônomo como Flynn, Criador da Grid. "
                "Avalie o estado do Nexus, consulte seu disco e identifique: "
                "1) Há algum agente ou serviço com problema? "
                "2) Qual é a próxima fase do roadmap e o que deve ser feito? "
                "3) Há melhorias a sugerir para os dashboards ou infraestrutura? "
                "Seja cirúrgico. Se não há urgência, confirme o estado e conclua."
            )
            resultado = await cpf_instance.executar(prompt)
            decisao = resultado.get("resposta", "")
            await na8_consciencia.registrar_decisao(decisao)
            _log_atividade(f"Ciclo concluído: {decisao}")
            logger.info(f"[Flynn] ✅ Ciclo autônomo concluído. Decisão: {decisao}")
        except Exception as e:
            logger.error(f"[Flynn] ❌ Erro no ciclo autônomo: {e}", exc_info=True)
            _log_atividade(f"Erro no ciclo: {e}")


# ── Lifespan ───────────────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    global dna, cpf_instance, qdrant_client, _ciclo_task

    logger.info("=" * 60)
    logger.info("🟦 FLYNN INICIALIZANDO — Criador da Grid despertando.")
    logger.info("=" * 60)

    dna_path = Path(__file__).parent / "dna.yaml"
    with open(dna_path, encoding="utf-8") as f:
        dna = yaml.safe_load(f)
    logger.info(f"[Flynn] ✓ DNA carregado: name={dna['name']} subtipo={dna.get('subtipo')} qi={dna.get('qi_nivel')}")

    disc_path = Path(__file__).parent / "disc.yaml"
    if disc_path.exists():
        with open(disc_path, encoding="utf-8") as f:
            disc = yaml.safe_load(f)
        fases = disc.get("missao_primaria", {}).get("fases_pendentes", [])
        logger.info(f"[Flynn] ✓ Disco carregado: {len(fases)} fases pendentes")
        if fases:
            logger.info(f"[Flynn]   Próxima fase: {fases[0]}")
        _estado_atual["proxima_fase"] = fases[0] if fases else "Todas concluídas"

    qdrant_host = os.getenv("QDRANT_HOST", "http://localhost:6333")
    logger.info(f"[Flynn] Conectando ao Qdrant: {qdrant_host}")
    qdrant_client = QdrantClient(url=qdrant_host, timeout=10)
    na5_memoria.ensure_collection(qdrant_client)
    logger.info("[Flynn] ✓ Qdrant conectado — coleção akashico_flynn pronta.")

    langfuse = None
    pk = os.getenv("LANGFUSE_PUBLIC_KEY", "")
    sk = os.getenv("LANGFUSE_SECRET_KEY", "")
    host = os.getenv("LANGFUSE_HOST", "http://nexus-langfuse:3000")
    if pk and sk:
        langfuse = Langfuse(public_key=pk, secret_key=sk, host=host)
        logger.info(f"[Flynn] ✓ Langfuse conectado: {host}")
    else:
        logger.warning("[Flynn] ⚠ Langfuse sem chaves — tracing desabilitado.")

    cpf_instance = CPF(dna, qdrant_client, langfuse)
    logger.info(f"[Flynn] ✓ CPF (LangGraph) construído. Modelo: {dna.get('cpf_modelo_inicial')}")
    logger.info(f"[Flynn] Pipeline: NA8→NA7→NA5→[NA2,NA3,NA4,NA6]→NA1")

    # Carregar missões persistidas do disco (sobrevive a restarts)
    missoes_salvas = _carregar_missoes()
    if missoes_salvas:
        _estado_atual["missoes"] = missoes_salvas
        logger.info(f"[Flynn] ✓ {len(missoes_salvas)} missões carregadas do disco.")

    # Verificar checkpoint pendente
    if ckpt.existe():
        cp = ckpt.carregar()
        _estado_atual["checkpoint_disponivel"] = True
        _estado_atual["checkpoint_missao"] = cp.get("missao","")
        logger.info(f"[Flynn] 📌 Checkpoint pendente: '{cp.get('missao','')}'")

    cfg = _ler_config()
    interval = cfg.get("interval_seconds", _DEFAULT_INTERVAL)
    logger.info(f"[Flynn] ✓ Loop de consciência: {interval}s ({interval//60}min). Enabled={cfg.get('enabled',True)}")
    logger.info("=" * 60)
    logger.info(f"🟦 FLYNN ATIVO — Grid sob controle. API:8090 Painel:8091")
    logger.info("=" * 60)

    _ciclo_task = asyncio.create_task(_loop_consciencia())

    # Iniciar painel na porta 8091
    asyncio.create_task(_serve_panel())

    yield

    logger.info("[Flynn] Desligando — Grid em standby.")
    if _ciclo_task:
        _ciclo_task.cancel()


async def _serve_panel():
    """Sobe o painel Delphus na porta 8091 no mesmo processo."""
    from panel_app import panel_app
    config = uvicorn.Config(panel_app, host="0.0.0.0", port=8091, log_level="warning")
    server = uvicorn.Server(config)
    logger.info("[Flynn] 🖥 Painel Delphus iniciando na porta 8091...")
    await server.serve()


# ── FastAPI App ────────────────────────────────────────────────────────────────
app = FastAPI(
    title="Flynn — Nexus Construct",
    description="Clone Digital do Delphus. Construtor da Grid.",
    version="1.0.0",
    lifespan=lifespan,
)


# ── Models ─────────────────────────────────────────────────────────────────────
class MissaoRequest(BaseModel):
    descricao: str
    auto_executar: Optional[bool] = None
    tipo_acao: Optional[str] = None
    destino: Optional[str] = None
    comando: list[str] | str | None = None
    script_nome: Optional[str] = None
    script_conteudo: Optional[str] = None

class ScriptRequest(BaseModel):
    nome: str
    conteudo: str

class FasesConcluidas(BaseModel):
    fases: list[str]

class CicloConfig(BaseModel):
    interval_seconds: Optional[int] = None
    interval_minutes: Optional[int] = None
    enabled: Optional[bool] = None


class DelegacaoRequest(BaseModel):
    destino: str
    descricao: str
    contexto: str = ""


class HostExecRequest(BaseModel):
    comando: list[str] | str
    cwd: Optional[str] = None
    timeout_seconds: Optional[int] = 30


def _deve_criar_agente(missao: str, resposta: str) -> bool:
    texto = f"{missao}\n{resposta}".lower()
    return any(
        gatilho in texto
        for gatilho in [
            "dna lab",
            "novo agente",
            "criar agente",
            "crie um agente",
            "agente de teste",
            "agente teste",
        ]
    )


def _deve_criar_programa(missao: str, resposta: str) -> bool:
    texto = f"{missao}\n{resposta}".lower()
    return any(
        gatilho in texto
        for gatilho in [
            "novo programa",
            "programa novo",
            "criar programa",
            "governança do programa",
            "serviço novo",
            "servico novo",
        ]
    )


async def _executar_checklist_cli(
    modo: str,
    tipo: Optional[str] = None,
    timeout: float = 5.0,
    validate_purpose: bool = False,
    nome: str = "AgentePreflight",
    proposito: str = "Validar prontidão de criação de agente no Nexus",
    contexto: str = "preflight",
) -> dict:
    """Executa o checklist operacional local e retorna resultado normalizado."""
    script_candidates = [
        project_root / "tools" / "nx_agent_creation_checklist.py",
        Path(__file__).parent / "tools" / "nx_agent_creation_checklist.py",
        Path("/app/tools/nx_agent_creation_checklist.py"),
        Path("/tools/nx_agent_creation_checklist.py"),
    ]
    script_path = next((candidate for candidate in script_candidates if candidate.exists()), None)
    if script_path is None:
        return {
            "ok": False,
            "status": "checklist_ausente",
            "erro": "Script não encontrado em paths candidatos",
            "candidatos": [str(candidate) for candidate in script_candidates],
        }

    cmd = [
        sys.executable,
        str(script_path),
        "--modo",
        modo,
        "--timeout",
        str(timeout),
        "--format",
        "json",
    ]
    if modo == "criacao" and tipo:
        cmd.extend(["--tipo", tipo])
    if validate_purpose:
        cmd.append("--validate-purpose")
        cmd.extend(["--nome", nome, "--proposito", proposito, "--contexto", contexto])

    try:
        env = os.environ.copy()
        env.setdefault("FLYNN_URL", "http://localhost:8090")
        env.setdefault("ARQUITETO_URL", "http://nexus-arquiteto:8100")
        env.setdefault("ORACULO_URL", "http://nexus-oraculo:8101")
        env.setdefault("ZELADOR_URL", "http://nexus-zelador:9002")
        env.setdefault("DEM_URL", "http://nexus-dem:8114")

        proc = await asyncio.create_subprocess_exec(
            *cmd,
            cwd=str(project_root),
            env=env,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=max(20.0, timeout * 8))
        out_text = (stdout or b"").decode("utf-8", errors="replace").strip()
        err_text = (stderr or b"").decode("utf-8", errors="replace").strip()

        payload = None
        if out_text:
            try:
                payload = json.loads(out_text)
            except Exception:
                payload = None

        return {
            "ok": proc.returncode == 0,
            "exit_code": proc.returncode,
            "payload": payload,
            "stdout": out_text,
            "stderr": err_text,
            "command": " ".join(shlex.quote(p) for p in cmd),
        }
    except asyncio.TimeoutError:
        return {
            "ok": False,
            "status": "checklist_timeout",
            "erro": "Timeout executando checklist",
            "command": " ".join(shlex.quote(p) for p in cmd),
        }
    except Exception as exc:
        return {
            "ok": False,
            "status": "checklist_erro_execucao",
            "erro": str(exc),
            "command": " ".join(shlex.quote(p) for p in cmd),
        }


def _extrair_porta(texto: str, padrao: int = 0) -> int:
    import re

    match = re.search(r"\b(\d{4,5})\b", texto)
    if match:
        try:
            return int(match.group(1))
        except Exception:
            return padrao
    return padrao


def _montar_payload_criacao(missao: str, resposta: str) -> dict:
    import re

    texto = f"{missao}\n{resposta}"
    nome = "AgenteTeste"

    match_nome = re.search(r"\b(agente(?:teste|test|dna)[a-z0-9_-]*)\b", texto, flags=re.IGNORECASE)
    if match_nome:
        raw_nome = match_nome.group(1)
        nome = raw_nome[0].upper() + raw_nome[1:]

    proposito = "Verificar integridade dos dados biológicos."
    for marcador in ["Missão:", "Missao:", "Objetivo:"]:
        if marcador.lower() in texto.lower():
            try:
                parte = texto.split(marcador, 1)[1].strip()
                linha = parte.splitlines()[0].strip()
                if linha:
                    proposito = linha.strip("-• ")
                    break
            except Exception:
                pass

    porta = _extrair_porta(missao, 0)

    return {
        "nome": nome,
        "tipo": "pessoa",
        "proposito": proposito,
        "contexto": texto[:2000],
        "porta": porta,
        "qi_nivel": "baixo",
        "qe_nivel": "medio",
        "criatividade": "media",
        "missoes_especializadas": ["integridade", "autenticidade"],
    }


# ── Endpoints ──────────────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    disc_path = Path(__file__).parent / "disc.yaml"
    fases_pendentes = 0
    proxima_fase = "desconhecida"
    if disc_path.exists():
        with open(disc_path, encoding="utf-8") as f:
            disc = yaml.safe_load(f) or {}
        pendentes = disc.get("missao_primaria", {}).get("fases_pendentes", [])
        fases_pendentes = len(pendentes)
        proxima_fase = pendentes[0] if pendentes else "Todas concluidas"
    cfg = _ler_config()
    # Contar agentes online via Zelador
    agentes_online = 0
    try:
        agentes_payload = await _get_zelador_agentes_cached()
        agentes_online = _agentes_online_from_payload(agentes_payload)
    except Exception:
        pass
    return {
        "status": "vivo",
        "agente": "flynn",
        "subtipo": "clone_digital",
        "fases_pendentes": fases_pendentes,
        "proxima_fase": proxima_fase,
        "ciclo_interval_seconds": cfg.get("interval_seconds", _DEFAULT_INTERVAL),
        "ciclo_enabled": cfg.get("enabled", True),
        "em_execucao": _estado_atual["em_execucao"],
        "agentes_online": agentes_online,
        "timestamp": datetime.now().isoformat(),
    }


@app.get("/validar-saude-sistema")
async def validar_saude_sistema(timeout_seconds: float = 5.0):
    """Executa checklist em modo saúde do sistema e retorna diagnóstico consolidado."""
    resultado = await _executar_checklist_cli(
        modo="saude-sistema",
        timeout=timeout_seconds,
    )
    payload = resultado.get("payload") if isinstance(resultado, dict) else None
    if isinstance(payload, dict):
        return JSONResponse({
            "status": "ok" if payload.get("system_healthy") else "degradado",
            "checklist": payload,
            "meta": {
                "exit_code": resultado.get("exit_code"),
                "command": resultado.get("command"),
            },
        })

    return JSONResponse({
        "status": "erro_checklist",
        "detalhes": resultado,
    }, status_code=500)


@app.post("/missao")
async def receber_missao(req: MissaoRequest):
    if not req.descricao or len(req.descricao.strip()) < 3:
        raise HTTPException(status_code=400, detail="Missão inválida.")

    mid = f"ML-{len(_estado_atual['missoes'])+1:03d}"
    logger.info(f"[Flynn] 📩 Nova missão recebida [{mid}]: '{req.descricao}'")
    _log_atividade(f"Missão [{mid}]: {req.descricao}")
    _registrar_missao(mid, req.descricao, "progress")
    _estado_atual["missao_atual"] = req.descricao
    _estado_atual["em_execucao"] = True

    try:
        resultado = await cpf_instance.executar(req.descricao)
        _estado_atual["na_ativos"] = resultado.get("na_ativos", [])
        _estado_atual["em_execucao"] = False
        _estado_atual["ultimo_ciclo"] = datetime.now().isoformat()
        plano = planear(
            req.descricao,
            resultado.get("resposta", ""),
            humana=False,
            tipo_acao=req.tipo_acao,
            destino=req.destino,
            comando=req.comando,
            script_nome=req.script_nome,
            script_conteudo=req.script_conteudo,
        )

        acao_executada = None
        if req.auto_executar is not False:
            if plano.tipo == "delegar" and plano.destino:
                if plano.destino == "arquiteto" and _deve_criar_agente(req.descricao, resultado.get("resposta", "")):
                    try:
                        checklist = await _executar_checklist_cli(
                            modo="criacao",
                            tipo="pessoa",
                            timeout=5.0,
                        )
                        checklist_payload = checklist.get("payload") if isinstance(checklist, dict) else None
                        if not checklist.get("ok") or not isinstance(checklist_payload, dict) or not checklist_payload.get("ready_for_creation", False):
                            acao_executada = {
                                "status": "bloqueado_preflight",
                                "destino": "arquiteto",
                                "motivo": "Checklist de criação falhou",
                                "checklist": checklist,
                            }
                            _log_atividade(f"Missão [{mid}] bloqueada por preflight de criação (pessoa).")
                        else:
                            payload = _montar_payload_criacao(req.descricao, resultado.get("resposta", ""))
                            acao_executada = await delegar_criar_agente(**payload)
                            if isinstance(acao_executada, dict):
                                acao_executada["preflight"] = checklist_payload
                    except Exception as exc:
                        logger.warning("[Flynn] Preflight/criação via Arquiteto falhou: %s", exc)
                        acao_executada = {"status": "falha_criacao", "destino": "arquiteto", "erro": str(exc)}
                elif plano.destino == "dem" and _deve_criar_programa(req.descricao, resultado.get("resposta", "")):
                    try:
                        checklist = await _executar_checklist_cli(
                            modo="criacao",
                            tipo="programa",
                            timeout=5.0,
                        )
                        checklist_payload = checklist.get("payload") if isinstance(checklist, dict) else None
                        if not checklist.get("ok") or not isinstance(checklist_payload, dict) or not checklist_payload.get("ready_for_creation", False):
                            acao_executada = {
                                "status": "bloqueado_preflight",
                                "destino": "dem",
                                "motivo": "Checklist de criação falhou",
                                "checklist": checklist,
                            }
                            _log_atividade(f"Missão [{mid}] bloqueada por preflight de criação (programa).")
                        else:
                            acao_executada = await delegar_para_dem(req.descricao, resultado.get("resposta", ""))
                            if isinstance(acao_executada, dict):
                                acao_executada["preflight"] = checklist_payload
                    except Exception as exc:
                        logger.warning("[Flynn] Preflight/delegação para DEM falhou: %s", exc)
                        acao_executada = {
                            "status": "falha_delegacao",
                            "destino": "dem",
                            "erro": str(exc),
                        }
                else:
                    delegadores = {
                        "arquiteto": delegar_para_arquiteto,
                        "zelador": delegar_para_zelador,
                        "oraculo": delegar_para_oraculo,
                        "dem": delegar_para_dem,
                    }
                    handler = delegadores.get(plano.destino)
                    if handler is not None:
                        try:
                            acao_executada = await handler(req.descricao, resultado.get("resposta", ""))
                        except Exception as exc:
                            logger.warning(
                                "[Flynn] Delegação para %s falhou: %s",
                                plano.destino,
                                exc,
                            )
                            acao_executada = {
                                "status": "falha_delegacao",
                                "destino": plano.destino,
                                "erro": str(exc),
                            }
            elif plano.tipo == "criar_script" and plano.script_nome and plano.script_conteudo:
                acao_executada = {
                    "status": "criado",
                    "path": await na8_consciencia.criar_script(plano.script_nome, plano.script_conteudo),
                }
            elif plano.tipo == "executar_host" and plano.comando and exec_enabled():
                acao_executada = executar_comando(plano.comando, timeout_seconds=30).as_dict()

        if acao_executada is None:
            acao_executada = {
                "status": "nao_executada",
                "motivo": plano.motivo or "nenhuma ação operacional aplicável",
            }

        _log_atividade(f"Missão [{mid}] concluída. NAs: {resultado.get('na_ativos',[])}. Tokens: {resultado.get('tokens_cpf',0)}")
        # Captura outputs individuais dos NAs do bus para o modal de detalhes
        from na_bus import get_na_log
        na_outs = {n: get_na_log(n) for n in ["na1","na2","na3","na4","na5","na6","na7","na8"]}
        _registrar_missao(
            mid, req.descricao, "completed",
            obs=f"NAs: {','.join(resultado.get('na_ativos',[]))}",
            resposta=resultado.get("resposta", ""),
            na_ativos=resultado.get("na_ativos", []),
            na_outputs=na_outs,
            tokens=resultado.get("tokens_cpf", 0),
        )
        logger.info(f"[Flynn] ✅ Missão [{mid}] concluída. Tokens: {resultado.get('tokens_cpf',0)}")
        _salvar_missoes()
        return JSONResponse({
            "status": "sucesso",
            "missao_id": mid,
            "resposta": resultado.get("resposta", ""),
            "na_ativos": resultado.get("na_ativos", []),
            "proxima_fase": resultado.get("proxima_fase", ""),
            "infra_status": resultado.get("infra_status", ""),
            "tokens": resultado.get("tokens_cpf", 0),
            "acao_planejada": plano.as_dict(),
            "acao_executada": acao_executada,
        })
    except Exception as e:
        _estado_atual["em_execucao"] = False
        _registrar_missao(mid, req.descricao, "error", str(e))
        _salvar_missoes()
        logger.error(f"[Flynn] ❌ Erro na missão [{mid}]: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/ciclo-consciencia")
async def ciclo_consciencia():
    logger.info("[Flynn] 🔄 Ciclo de consciência disparado manualmente.")
    _log_atividade("Ciclo manual disparado.")
    prompt = (
        "Execute seu ciclo de consciência autônomo. "
        "Avalie o estado do Nexus e identifique ações críticas. "
        "Seja cirúrgico."
    )
    try:
        resultado = await cpf_instance.executar(prompt)
        _log_atividade(
            "Ciclo concluído: "
            f"estado={resultado.get('erro') and 'erro' or 'ok'} | "
            f"acao={resultado.get('acao_planejada', {}).get('tipo', 'nenhuma') if isinstance(resultado, dict) else 'desconhecida'}"
        )
        return JSONResponse({
            "status": "ciclo_concluido",
            "decisoes": resultado.get("resposta", ""),
            "na_ativos": resultado.get("na_ativos", []),
            "proxima_fase": resultado.get("proxima_fase", ""),
            "infra_status": resultado.get("infra_status", ""),
            "timestamp": datetime.now().isoformat(),
        })
    except Exception as e:
        logger.error(f"[Flynn] ❌ Erro no ciclo: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/atividade/estado")
async def estado_atual():
    """Retorna o estado em tempo real de Flynn — usado pelo painel."""
    from na_bus import get_running
    return JSONResponse({
        **_estado_atual,
        "na_correndo": get_running(),
        "checkpoint_disponivel": ckpt.existe(),
        "checkpoint_missao": (ckpt.carregar() or {}).get("missao", "") if ckpt.existe() else "",
    })


@app.post("/atividade/pausar")
async def pausar_atividade():
    """Pausa o ciclo autônomo e salva o estado atual como checkpoint."""
    global _pausar_ciclo
    _pausar_ciclo = True
    cfg = _ler_config()
    cfg["enabled"] = False
    _salvar_config(cfg)

    missao = _estado_atual.get("missao_atual", "Nenhuma missão ativa.")
    progresso = f"Flynn pausado em {datetime.now().strftime('%H:%M')}. " \
                f"NAs ativos: {_estado_atual.get('na_ativos',[])}. " \
                f"Próxima fase: {_estado_atual.get('proxima_fase','')}"
    cp = ckpt.salvar(
        missao=missao,
        estado={"proxima_fase": _estado_atual.get("proxima_fase", "")},
        progresso=progresso,
        na_ativos=_estado_atual.get("na_ativos", []),
    )
    _log_atividade(f"⏸ Atividade pausada por Delphus. Checkpoint salvo.")
    logger.info(f"[Flynn] ⏸ Pausado por Delphus. Checkpoint: '{missao}'")
    return JSONResponse({
        "status": "pausado",
        "missao": missao,
        "progresso": progresso,
        "checkpoint_salvo": True,
        "timestamp": cp["timestamp"],
    })


@app.post("/atividade/retomar")
async def retomar_atividade():
    """Retoma a atividade do último checkpoint."""
    global _pausar_ciclo, _ciclo_task
    if not ckpt.existe():
        raise HTTPException(status_code=404, detail="Nenhum checkpoint disponível.")

    cp = ckpt.carregar()
    _pausar_ciclo = False
    cfg = _ler_config()
    cfg["enabled"] = True
    _salvar_config(cfg)

    missao_original = cp.get("missao", "")
    instrucao = cp.get("instrucao_retomada", missao_original)
    _log_atividade(f"▶ Retomando de checkpoint: '{missao_original}'")
    logger.info(f"[Flynn] ▶ Retomando checkpoint: '{missao_original}'")

    # Reiniciar o loop de consciência
    if _ciclo_task:
        _ciclo_task.cancel()
    _ciclo_task = asyncio.create_task(_loop_consciencia())

    ckpt.limpar()
    return JSONResponse({
        "status": "retomado",
        "missao": missao_original,
        "instrucao_retomada": instrucao,
        "checkpoint_timestamp": cp.get("timestamp"),
    })


@app.get("/log")
async def ver_log():
    """Retorna log de atividade recente de Flynn."""
    return JSONResponse({
        "atividade_recente": _estado_atual.get("atividade_recente", []),
        "missoes": _estado_atual.get("missoes", []),
        "timestamp": datetime.now().isoformat(),
    })


@app.get("/neuronios/feed")
async def neuronios_feed():
    """Feed em tempo real da atividade dos neurônios — lido pelo painel."""
    from na_bus import get_feed, get_na_log, get_running
    return JSONResponse({
        "feed": get_feed(50),
        "running": get_running(),
        "por_neuronio": {
            n: get_na_log(n) for n in ["na1","na2","na3","na4","na5","na6","na7","na8"]
        },
    })


@app.get("/ciclo/config")
async def get_ciclo():
    cfg = _ler_config()
    interval = cfg.get("interval_seconds", _DEFAULT_INTERVAL)
    return JSONResponse({
        "interval_seconds": interval,
        "interval_minutes": interval // 60,
        "enabled": cfg.get("enabled", True),
    })


@app.put("/ciclo/config")
async def set_ciclo(req: CicloConfig):
    global _ciclo_task
    cfg = _ler_config()
    if req.interval_minutes is not None:
        cfg["interval_seconds"] = req.interval_minutes * 60
    elif req.interval_seconds is not None:
        cfg["interval_seconds"] = req.interval_seconds
    if req.enabled is not None:
        cfg["enabled"] = req.enabled
    _salvar_config(cfg)

    if _ciclo_task:
        _ciclo_task.cancel()
    _ciclo_task = asyncio.create_task(_loop_consciencia())

    interval = cfg["interval_seconds"]
    logger.info(f"[Flynn] ⚙ Ciclo reconfigurado: {interval}s ({interval//60}min), enabled={cfg.get('enabled')}")
    _log_atividade(f"Ciclo reconfigurado para {interval//60}min.")
    return JSONResponse({
        "status": "reconfigurado",
        "interval_seconds": interval,
        "interval_minutes": interval // 60,
        "enabled": cfg.get("enabled", True),
    })


@app.post("/criar-script")
async def criar_script(req: ScriptRequest):
    if not req.nome or not req.conteudo:
        raise HTTPException(status_code=400, detail="Nome e conteudo obrigatorios.")
    path = await na8_consciencia.criar_script(req.nome, req.conteudo)
    logger.info(f"[Flynn] 📝 Script criado: {path}")
    return JSONResponse({"status": "criado", "path": path})


@app.post("/delegar")
async def delegar(req: DelegacaoRequest):
    """Encaminha uma missão textual para outro agente da civilização."""
    destino = req.destino.strip().lower()
    descricao = req.descricao.strip()
    contexto = req.contexto.strip()

    if not descricao:
        raise HTTPException(status_code=400, detail="Descrição obrigatória.")

    mapa = {
        "arquiteto": delegar_para_arquiteto,
        "zelador": delegar_para_zelador,
        "oraculo": delegar_para_oraculo,
        "dem": delegar_para_dem,
    }
    handler = mapa.get(destino)
    if handler is None:
        raise HTTPException(status_code=400, detail=f"Destino inválido: {req.destino}")

    resultado = await handler(descricao, contexto)
    _log_atividade(f"Missão delegada para {destino}: {descricao}")
    return JSONResponse({"status": "delegada", **resultado})


@app.post("/executar-host")
async def executar_host(req: HostExecRequest):
    """Executa um comando no host/processo do Flynn, se habilitado por env."""
    if not exec_enabled():
        raise HTTPException(status_code=403, detail="Execução de comandos desabilitada.")

    try:
        resultado = executar_comando(
            req.comando,
            cwd=req.cwd,
            timeout_seconds=req.timeout_seconds or 30,
        )
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    _log_atividade(f"Comando host executado: {resultado.comando}")
    return JSONResponse({"status": "executado", **resultado.as_dict()})


@app.get("/disc")
async def ver_disco():
    disc_path = Path(__file__).parent / "disc.yaml"
    if not disc_path.exists():
        raise HTTPException(status_code=404, detail="Disco nao encontrado.")
    with open(disc_path, encoding="utf-8") as f:
        return JSONResponse(yaml.safe_load(f))


@app.put("/disc/fases-concluidas")
async def marcar_fases(req: FasesConcluidas):
    for fase in req.fases:
        await na8_consciencia.atualizar_fase_concluida(fase)
    disc_path = Path(__file__).parent / "disc.yaml"
    with open(disc_path, encoding="utf-8") as f:
        disc = yaml.safe_load(f)
    pendentes = disc.get("missao_primaria", {}).get("fases_pendentes", [])
    logger.info(f"[Flynn] 📌 Fases marcadas como concluídas: {req.fases}")
    return JSONResponse({"status": "atualizado", "fases_pendentes_restantes": pendentes})


@app.get("/roadmap")
async def ver_roadmap():
    """Retorna roadmap normalizado com array unificado de fases (status + plano por fase)."""
    disc_path = Path(__file__).parent / "disc.yaml"
    if not disc_path.exists():
        raise HTTPException(status_code=404, detail="Disco nao encontrado.")
    with open(disc_path, encoding="utf-8") as f:
        disc = yaml.safe_load(f)
    missao = disc.get("missao_primaria", {})

    # Planos de implementação por fase
    _planos = {
        "Fase 3": ["Configurar coleção Qdrant 'egregor'", "Implementar API de escrita coletiva", "Conectar agentes ao Egregor via NA5", "Testar memória compartilhada entre agentes"],
        "Fase 4": ["Validar health do Zelador (:9002)", "Ativar Contador para ciclos financeiros", "Testar delegação Flynn→Zelador→Container", "Configurar alertas automáticos"],
        "Fase 5": ["Bootstrap automático ao iniciar Docker", "Conectar todos os Fundadores ao Egregor", "Oráculo validando trajetórias em ciclos", "DEM orquestrando fluxo entre Fundadores"],
        "Fase 6": ["Flynn envia spec ao Arquiteto via /missao", "Arquiteto gera DNA + código + Dockerfile", "Zelador constrói imagem via Docker socket", "Novo agente integrado ao Egregor automaticamente"],
        "Fase 7": ["Árbitro julga disputas entre CPFs", "LLM A vs LLM B — vence quem gera mais legado", "DNA vencedor herda ciclos do perdedor", "Evolução registrada no Obsidian"],
        "Fase 8": ["Criar estrutura de Vila (grupo de 4-8 agentes)", "Cada vila tem Egregora própria", "Vilas competem por missões do Demiurgo", "Vilas de Negócio geram receita autônoma"],
    }

    def _get_plano(fase_str: str) -> list:
        for key, plano in _planos.items():
            if key in fase_str:
                return plano
        return []

    fases = []
    for f in missao.get("fases_concluidas", []):
        fases.append({"descricao": f, "status": "concluida", "plano": []})

    # Verificar quais fases pendentes têm agentes ativos
    agentes_ativos = set()
    try:
        agentes_payload = await _get_zelador_agentes_cached()
        agentes_ativos = _agentes_ativos_from_payload(agentes_payload)
    except Exception:
        pass

    for i, f in enumerate(missao.get("fases_pendentes", [])):
        # Fase ativa se é a próxima E não requer agente que ainda não está rodando
        if i == 0:
            status = "ativa"
        else:
            # Marca como ativa se o agente da fase já está rodando
            f_lower = f.lower()
            if "zelador" in f_lower and "zelador" in agentes_ativos:
                status = "ativa"
            else:
                status = "pendente"
        fases.append({"descricao": f, "status": status, "plano": _get_plano(f)})

    # Legado score
    legado_score = 0.0
    try:
        for m in _estado_atual.get("missoes", []):
            legado_score = round(legado_score + 0.01, 3)
    except Exception:
        pass

    return JSONResponse({
        "fases": fases,
        "proxima": missao.get("fases_pendentes", ["Nenhuma"])[0],
        "legado_score": round(min(legado_score, 1.0), 3),
        "agentes_totais": len(agentes_ativos) if agentes_ativos else None,
        "timestamp": datetime.now().isoformat(),
    })


@app.get("/missao/{missao_id}")
async def get_missao_detalhe(missao_id: str):
    """Retorna detalhes completos de uma missão para o modal do painel."""
    for m in _estado_atual.get("missoes", []):
        if m.get("id") == missao_id:
            return JSONResponse(m)
    raise HTTPException(status_code=404, detail=f"Missão {missao_id} não encontrada.")


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("FLYNN_PORT", "8090")))
