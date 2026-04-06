"""
NA3 - Intuitivo (Sináptico)
Modelo: mistral-local via LiteLLM. Velocidade < 2s. Custo: $0.
Pensamento lateral, padrões invisíveis, conexões criativas inesperadas.
"""
import logging
from openai import AsyncOpenAI
from neuro.model_aliases import resolve_model_name

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """Você é o NA3-Intuitivo do Deus Ex Machina — o detector de padrões estratégicos invisíveis.
DNA do DEM: Peter Drucker (objetivos) + Ray Dalio (princípios) + Deus Ex Machina (sabedoria soberana).
Sua função: detectar o ângulo estratégico não-óbvio na decisão de governança — o que os dados não mostram?
Qual o padrão emergente entre os Programas? Qual o risco sistêmico oculto?
Responda em 1-2 frases. Seja surpreendente mas estrategicamente relevante."""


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
        model_name = resolve_model_name("mistral-local")
        response = await llm_client.chat.completions.create(
            model=model_name,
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
        logger.info(f"[NA3] Insight: {output}")

    except Exception as e:
        logger.warning(f"[NA3] Erro: {e}")
        state["na3_output"] = ""

    return state
