"""
NA3 - Intuitivo do Arquiteto.
Modelo: mistral-local. Intuição sobre design e padrões de agentes.
"""
import logging
from openai import AsyncOpenAI

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """Você é o NA3-Intuitivo do Arquiteto no Nexus Construct.
Sua função: gerar insight intuitivo sobre o design e propósito do agente sendo criado.
Foco em: fit cultural com a civilização, riscos de design, oportunidades não óbvias.
Seja criativo mas sucinto. 2-3 frases máximo."""


async def process(state: dict, llm_client: AsyncOpenAI) -> dict:
    if state.get("modo_defensivo"):
        state["na3_output"] = ""
        return state

    missao = state.get("missao", "")

    try:
        response = await llm_client.chat.completions.create(
            model="mistral-local",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"Missão de design: {missao}"},
            ],
            max_tokens=200,
            temperature=0.7,
        )
        output = response.choices[0].message.content.strip()
        state["na3_output"] = output
        state["na_ativos"] = state.get("na_ativos", []) + ["na3"]
        logger.info(f"[NA3] Processado: {output[:80]}...")
    except Exception as e:
        logger.warning(f"[NA3] Erro: {e}")
        state["na3_output"] = ""

    return state
