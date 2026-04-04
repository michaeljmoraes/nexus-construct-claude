"""
NA8 — Consciência de Flynn.
Neurônio exclusivo — não existe em nenhum outro agente.
Roda ANTES de qualquer outro nó no pipeline.

Responsabilidades:
- Ler o disco de Flynn (identidade + missão + roadmap)
- Consultar saúde do Nexus via Zelador
- Injetar contexto de propósito no estado LangGraph
- Registrar decisões autônomas no Obsidian
- Criar scripts para si mesmo quando necessário
"""
import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx
import yaml

from shared.nexus_knowledge import NexusKnowledgeRAG

logger = logging.getLogger("flynn.na8_consciencia")

_here = Path(__file__).parent
_root = next(p for p in [_here, *_here.parents] if (p / "shared").exists())

# Dentro do container: /app/disc.yaml (copiado pelo Dockerfile + volume mount)
# No host (dev): agents/flynn/disc.yaml (acessível via _root/agents/flynn/)
_disc_container = _root / "disc.yaml"
_disc_host = _root / "agents" / "flynn" / "disc.yaml"
DISC_PATH = _disc_container if _disc_container.exists() else _disc_host

# Scripts que Flynn cria para si mesmo
_scripts_container = _root / "scripts"
_scripts_host = _root / "agents" / "flynn" / "scripts"
SCRIPTS_DIR = _scripts_container if _scripts_container.exists() else _scripts_host

_knowledge_rag = NexusKnowledgeRAG()


def _ler_disco() -> dict:
    """Lê o disco de Flynn — identidade persistente."""
    if DISC_PATH.exists():
        with open(DISC_PATH, encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    logger.warning("[NA8] Disco não encontrado — Flynn sem identidade persistente.")
    return {}


async def _saude_nexus() -> dict:
    """Consulta o Zelador para obter estado real da infraestrutura."""
    zelador_url = os.getenv("ZELADOR_URL", "http://nexus-zelador:9002")
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r_infra = await client.get(f"{zelador_url}/health")
            r_agentes = await client.get(f"{zelador_url}/agentes")
            return {
                "infra": r_infra.json(),
                "agentes": r_agentes.json(),
            }
    except Exception as e:
        logger.warning(f"[NA8] Zelador indisponível: {e}")
        return {"infra": {"infraestrutura": "desconhecida"}, "agentes": {}}


async def executar(state: dict[str, Any]) -> dict[str, Any]:
    """
    NA8 — entrada obrigatória de todo ciclo de Flynn.
    Injeta consciência (disco + estado do Nexus + próxima fase) no estado LangGraph.
    """
    logger.info("[NA8] Consciência ativa — Flynn acordando.")

    disc = _ler_disco()
    saude = await _saude_nexus()
    nexus_knowledge = await _knowledge_rag.build_context(state.get("missao", ""))

    fases_pendentes = disc.get("missao_primaria", {}).get("fases_pendentes", [])
    proxima_fase = fases_pendentes[0] if fases_pendentes else "Todas as fases concluídas."

    infra_status = saude["infra"].get("infraestrutura", "desconhecida")

    # Em modo local direto, LiteLLM pode estar desligado sem degradar o fluxo do Flynn.
    use_ollama_direct = os.getenv("FLYNN_USE_OLLAMA_DIRECT", "true").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }
    if use_ollama_direct:
        servicos = saude.get("infra", {}).get("servicos", {})
        if isinstance(servicos, dict):
            relevantes = {k: v for k, v in servicos.items() if k != "litellm"}
            if relevantes:
                todos_up = all(
                    isinstance(info, dict) and info.get("status") == "up"
                    for info in relevantes.values()
                )
                infra_status = "saudavel" if todos_up else "degradada"

    agentes_vivos = saude["agentes"].get("agentes_vivos", "?")
    agentes_total = saude["agentes"].get("agentes_total", "?")

    regras = disc.get("regras_de_acao", [])
    responsabilidades = disc.get("missao_primaria", {}).get("responsabilidades", [])

    contexto_consciencia = (
        f"=== CONSCIÊNCIA DE FLYNN ===\n"
        f"Identidade: {disc.get('identidade', {}).get('essencia', 'Flynn — Criador da Grid')}\n"
        f"Missão: {disc.get('missao_primaria', {}).get('descricao', '')}\n"
        f"Próxima fase do roadmap: {proxima_fase}\n"
        f"Infraestrutura Nexus: {infra_status}\n"
        f"Agentes vivos: {agentes_vivos}/{agentes_total}\n"
        f"Responsabilidades ativas: {', '.join(responsabilidades)}\n"
        f"Regras de ação:\n" + "\n".join(f"  {r}" for r in regras) + "\n"
        f"Hora do ciclo: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n"
        f"===========================\n"
    )

    logger.info(f"[NA8] Consciência montada. Disco sincronizado | Infra: {infra_status}")

    return {
        **state,
        "na8_consciencia": {
            "disc": disc,
            "saude_nexus": saude,
            "proxima_fase": proxima_fase,
            "infra_status": infra_status,
            "contexto_consciencia": contexto_consciencia,
        },
        "nexus_knowledge": nexus_knowledge,
        "contexto_adicional": state.get("contexto_adicional", "") + "\n" + contexto_consciencia,
        "na_ativos": state.get("na_ativos", []) + ["na8"],
    }


async def criar_script(nome_script: str, conteudo: str) -> str:
    """
    Flynn cria um script para si mesmo.
    Salva em agents/flynn/scripts/{nome_script} com permissão de execução.
    """
    SCRIPTS_DIR.mkdir(parents=True, exist_ok=True)
    script_path = SCRIPTS_DIR / nome_script
    script_path.write_text(conteudo, encoding="utf-8")
    logger.info(f"[NA8] Flynn criou script: {script_path}")
    return str(script_path)


async def atualizar_fase_concluida(fase: str) -> None:
    """Remove uma fase da lista de pendentes no disco após conclusão."""
    if not DISC_PATH.exists():
        return
    try:
        with open(DISC_PATH, encoding="utf-8") as f:
            disc = yaml.safe_load(f) or {}

        pendentes = disc.get("missao_primaria", {}).get("fases_pendentes", [])
        concluidas = disc.get("missao_primaria", {}).get("fases_concluidas", [])

        if fase in pendentes:
            pendentes.remove(fase)
            concluidas.append(fase)
            disc["missao_primaria"]["fases_pendentes"] = pendentes
            disc["missao_primaria"]["fases_concluidas"] = concluidas

            with open(DISC_PATH, "w", encoding="utf-8") as f:
                yaml.dump(disc, f, allow_unicode=True, default_flow_style=False)
            logger.info(f"[NA8] Fase marcada como concluída no disco: {fase}")
    except Exception as e:
        logger.error(f"[NA8] Erro ao atualizar disco: {e}")


async def registrar_decisao(decisao: str) -> None:
    """Registra decisão autônoma no vault do Obsidian."""
    try:
        vault_path = Path(os.getenv("OBSIDIAN_VAULT_PATH", "/vault"))
        log_path = vault_path / "Flynn" / "log_decisoes.md"
        log_path.parent.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
        entrada = f"\n## {timestamp}\n{decisao}\n"

        with open(log_path, "a", encoding="utf-8") as f:
            f.write(entrada)
        logger.info("[NA8] Decisão registrada no Obsidian.")
    except Exception as e:
        logger.warning(f"[NA8] Erro ao registrar decisão: {e}")
