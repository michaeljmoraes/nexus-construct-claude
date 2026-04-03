"""
NA3 - Intuitivo de AgenteTeste03.
Modelo: mistral-local via LiteLLM. $0. Insight criativo e lateral.
"""
import logging
from openai import AsyncOpenAI

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """Você é o NA3-Intuitivo de AgenteTeste03 no Nexus Construct.
Sua função: gerar insight criativo, lateral e não-óbvio sobre a missão.
Contexto do agente: ** Avaliar dispositivos iOS e coletar feedback do usuário para o desenvolvimento futuro da Apple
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
                {"role": "user", "content": f"Missão: {missao}"},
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