"""
NA7 - Primitivo de AgenteTesteMatriz092026.
Lógica pura de regras, sem LLM. Velocidade < 50ms.
"""
import logging

logger = logging.getLogger(__name__)


def check(state: dict) -> dict:
    """Verifica condições críticas antes de qualquer processamento LLM."""
    ciclos_restantes = state.get("ciclos_restantes")
    ciclos_totais = state.get("ciclos_totais")
    modo_defensivo = False
    alertas = []

    # Regra 1: ciclos críticos (apenas para Pessoas Agentes com ciclos finitos)
    if ciclos_totais and ciclos_restantes is not None:
        if ciclos_totais > 0 and (ciclos_restantes / ciclos_totais) < 0.30:
            modo_defensivo = True
            alertas.append(f"ciclos_criticos: {ciclos_restantes}/{ciclos_totais}")
            logger.warning(f"[NA7] Modo defensivo: ciclos críticos {ciclos_restantes}/{ciclos_totais}")

    # Regra 2: missão vazia
    missao = state.get("missao", "")
    if not missao or len(missao.strip()) < 3:
        modo_defensivo = True
        alertas.append("missao_invalida")
        logger.warning("[NA7] Missão inválida detectada")

    # Regra 3: ataque Smith
    if state.get("smith_attack", False):
        modo_defensivo = True
        alertas.append("smith_attack")
        logger.critical("[NA7] ATAQUE SMITH DETECTADO — modo defensivo máximo")

    state["modo_defensivo"] = modo_defensivo
    state["na7_alertas"] = alertas
    state["na7_ativo"] = True

    if modo_defensivo:
        state["na_ativos"] = state.get("na_ativos", []) + ["na7"]

    return state