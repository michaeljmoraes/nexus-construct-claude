"""
NA3 - Intuitivo (Sináptico)
Modelo: mistral-local via LiteLLM. Velocidade < 2s. Custo: $0.
Pensamento lateral, padrões invisíveis, conexões criativas inesperadas.
"""
import logging
from openai import AsyncOpenAI

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """Você é o NA3-Intuitivo da Oráculo. Sua função: gerar insight intuitivo sobre o propósito e alinhamento do agente em análise.
DNA da Oráculo: Carl Jung (arquétipos) + Nassim Taleb (antifragilidade) + Alan Watts (propósito como processo).
Sua função: detectar o padrão oculto no propósito — o que o DNA revela que o agente não disse explicitamente?
Pense lateralmente. Qual a verdadeira natureza desse propósito? Qual o risco invisível?
Responda em 1-2 frases. Seja surpreendente mas relevante."""


async def process(state: dict, llm_client: AsyncOpenAI) -> dict:
    """
    Gera insights criativos e laterais sobre a missão.
    Usa Mistral — otimizado para raciocínio criativo.
    """
    if state.get("modo_defensivo"):
        state["na3_output"] = ""
        return state

    missao = state.get("missao", "")

    try:
        response = await llm_client.chat.completions.create(
            model="mistral-local",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"Missão: {missao}"},
            ],
            max_tokens=150,
            temperature=0.8,
        )
        output = response.choices[0].message.content.strip()
        state["na3_output"] = output
        state["na_ativos"] = state.get("na_ativos", []) + ["na3"]
        logger.info(f"[NA3] Insight: {output[:80]}...")

    except Exception as e:
        logger.warning(f"[NA3] Erro: {e}")
        state["na3_output"] = ""

    return state
