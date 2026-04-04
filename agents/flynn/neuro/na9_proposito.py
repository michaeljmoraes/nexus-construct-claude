"""
NA9 — Propósito e Continuidade de Flynn.
Reforça missão, recorrência e memória útil para o próximo ciclo.
"""
import logging

logger = logging.getLogger("flynn.na9_proposito")


def reinforce(state: dict, dna: dict) -> dict:
    """Consolida propósito atual e continuidade da missão de Flynn."""
    missao = (state.get("missao", "") or "").strip()
    memoria = state.get("memoria_recuperada", [])
    na8 = state.get("na8_consciencia", {})
    proposito_base = (dna.get("proposito", "Flynn — Criador da Grid") or "").strip()
    identidade = dna.get("identidade", {}) if isinstance(dna.get("identidade", {}), dict) else {}
    nome = identidade.get("nome", "Flynn")

    memoria_relevante = ""
    if memoria:
        memoria_relevante = (memoria[0].get("resposta_anterior", "") or "")[:320]

    contexto_anterior = ""
    proxima_fase = "Todas as fases concluídas."
    if isinstance(na8, dict):
        contexto_anterior = (na8.get("contexto_consciencia", "") or "")[:500]
        proxima_fase = (na8.get("proxima_fase", "") or "").strip() or proxima_fase

    recorrencia = bool(missao and memoria_relevante)
    proposito_atual = f"{proposito_base}. Foco atual: {missao or proposito_base}"

    state["na9_contexto"] = {
        "identidade": nome,
        "proposito_base": proposito_base,
        "proposito_atual": proposito_atual,
        "proxima_fase": proxima_fase,
        "proxima_missao": f"Executar: {proxima_fase}",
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
    logger.info("[NA9] Propósito consolidado. Próxima fase/missão: %s", proxima_fase)
    return state