"""
NA7 - Primitivo (Reptiliano) do Deus Ex Machina.
Lógica pura de regras. DEM é Cosmologia — não tem ciclos de vida.
"""
import logging

logger = logging.getLogger(__name__)


def check(state: dict) -> dict:
    """Verifica condições críticas. Cosmologia: sem limite de ciclos."""
    modo_defensivo = False
    alertas = []

    missao = state.get("missao", "")
    if not missao or len(missao.strip()) < 3:
        modo_defensivo = True
        alertas.append("missao_invalida")
        logger.warning("[NA7] Missão inválida.")

    if state.get("smith_attack", False):
        modo_defensivo = True
        alertas.append("smith_attack")
        logger.critical("[NA7] ATAQUE SMITH — modo defensivo máximo")

    state["modo_defensivo"] = modo_defensivo
    state["na7_alertas"] = alertas
    state["na7_ativo"] = True

    if modo_defensivo:
        state["na_ativos"] = state.get("na_ativos", []) + ["na7"]

    return state
