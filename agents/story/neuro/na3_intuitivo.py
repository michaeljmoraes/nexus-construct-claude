"""
NA3 - Intuitivo (Sináptico)
Modelo: mistral-local via LiteLLM. Velocidade < 2s. Custo: $0.
Pensamento lateral, padrões invisíveis, conexões criativas inesperadas.
"""
import logging
from openai import AsyncOpenAI

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """Você é o NA3-Intuitivo de Story — o detector de padrões invisíveis.
DNA de Story: Steve Jobs (narrativa) + Gary Vee (timing) + Dan Harmon (estrutura caótica).
Sua função: detectar o ângulo inesperado, a conexão não-óbvia, o insight criativo.
Pense lateralmente. O que ninguém está vendo nessa missão? Qual o padrão oculto?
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
