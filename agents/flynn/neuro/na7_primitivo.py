"""
NA7 - Primitivo (Reptiliano)
Lógica pura de regras, sem LLM. Velocidade < 50ms.
Detecta crises e ativa modo defensivo antes de qualquer processamento.
"""
import logging

logger = logging.getLogger(__name__)


def check(state: dict) -> dict:
    """
    Verifica condições críticas e ativa modo defensivo se necessário.
    Roda antes de qualquer NeuroAgente LLM.
    """
    ciclos_restantes = state.get("ciclos_restantes", 1000)
    ciclos_totais = state.get("ciclos_totais", 1000)
    modo_defensivo = False
    alertas = []

    # Regra 1: ciclos críticos (< 30% de vida restante)
    # Flynn é imortal (ciclos_totais=None) — pular esta verificação
    if ciclos_totais is not None and ciclos_totais > 0 and (ciclos_restantes / ciclos_totais) < 0.30:
        modo_defensivo = True
        alertas.append(f"ciclos_criticos: {ciclos_restantes}/{ciclos_totais}")
        logger.warning(f"[NA7] Modo defensivo: ciclos críticos {ciclos_restantes}/{ciclos_totais}")

    # Regra 2: missão vazia ou malformada
    missao = state.get("missao", "")
    if not missao or len(missao.strip()) < 3:
        modo_defensivo = True
        alertas.append("missao_invalida")
        logger.warning("[NA7] Missão inválida detectada")

    # Regra 3: flag de ataque Smith detectado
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
