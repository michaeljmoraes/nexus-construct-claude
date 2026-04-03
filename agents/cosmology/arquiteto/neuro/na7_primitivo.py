"""
NA7 - Primitivo (Reptiliano) do Arquiteto.
Lógica pura de regras. Arquiteto é Cosmologia — não tem ciclos de vida.
Valida requests de criação de agentes antes de qualquer processamento.
"""
import logging

logger = logging.getLogger(__name__)

# Nomes reservados que não podem ser criados via /criar-agente
NOMES_RESERVADOS = {
    "zelador", "arquiteto", "oraculo", "deus_ex_machina",
    "neo", "smith", "sati",  # criação especial
}


def check(state: dict) -> dict:
    """
    Verifica condições críticas. Arquiteto é Cosmologia — sem ciclos.
    Valida requests de criação de agentes.
    """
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

    # Regra específica do Arquiteto: bloqueio de criação de agentes reservados
    agente_alvo = state.get("agente_alvo", "")
    if agente_alvo.lower() in NOMES_RESERVADOS:
        modo_defensivo = True
        alertas.append(f"nome_reservado:{agente_alvo}")
        logger.warning(f"[NA7] Tentativa de criar agente reservado: {agente_alvo}")

    state["modo_defensivo"] = modo_defensivo
    state["na7_alertas"] = alertas
    state["na7_ativo"] = True

    if modo_defensivo:
        state["na_ativos"] = state.get("na_ativos", []) + ["na7"]

    return state
