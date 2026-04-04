"""
NA9 - Propósito e Continuidade do Arquiteto.
Reforça missão central, recorrência e memória útil para o próximo ciclo.
"""
import logging

logger = logging.getLogger(__name__)


def reinforce(state: dict, dna: dict) -> dict:
    """Consolida propósito atual e continuidade da missão."""
    missao = (state.get("missao", "") or "").strip()
    memoria = state.get("memoria_recuperada", [])
    na8 = state.get("na8_consciencia", {})
    disco = dna.get("disco_proposito", {}) if isinstance(dna.get("disco_proposito", {}), dict) else {}
    purpose = disco.get("purpose", {}) if isinstance(disco.get("purpose", {}), dict) else {}
    proposito_base = (
        purpose.get("base")
        or dna.get("proposito", "Agente da civilização Nexus Construct")
        or ""
    ).strip()
    identidade = dna.get("identidade", {}) if isinstance(dna.get("identidade", {}), dict) else {}
    nome = identidade.get("nome", "Arquiteto")
    iniciativa = (purpose.get("initiative", "") or "").strip()

    memoria_relevante = ""
    if memoria:
        memoria_relevante = (memoria[0].get("resposta_anterior", "") or "")[:320]

    contexto_anterior = ""
    if isinstance(na8, dict):
        contexto_anterior = (na8.get("contexto_consciencia", "") or "")[:500]

    recorrencia = bool(missao and memoria_relevante)
    proposito_atual = f"{proposito_base}. Foco atual: {missao or proposito_base}"
    foco_atual = (purpose.get("current_focus", "") or missao or proposito_base).strip()

    state["na9_contexto"] = {
        "identidade": nome,
        "proposito_base": proposito_base,
        "proposito_atual": proposito_atual,
        "disco_proposito": disco,
        "initiative": iniciativa,
        "foco_atual": foco_atual,
        "recorrencia": recorrencia,
        "memoria_relevante": memoria_relevante,
        "contexto_anterior": contexto_anterior,
        "ciclos_restantes": state.get("ciclos_restantes"),
        "ciclos_totais": state.get("ciclos_totais"),
        "proxima_reincidencia": (
            "Reavaliar a mesma intenção no próximo ciclo." if recorrencia else "Manter foco na missão atual."
        ),
    }

    state["na_ativos"] = state.get("na_ativos", []) + ["na9"]
    logger.info("[NA9] Propósito consolidado. Foco atual: %s", foco_atual)
    return state