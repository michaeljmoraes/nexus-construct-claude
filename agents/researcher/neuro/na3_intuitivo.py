"""
NA3 - Intuitivo de researcher.
Modelo: mistral:7b via Ollama. Insight criativo e lateral.
"""
import logging
from openai import AsyncOpenAI

logger = logging.getLogger("researcher.na3_intuitivo")

SYSTEM_PROMPT = """Você é o NA3-Intuitivo de researcher no Nexus Construct.
Sua função: gerar insight criativo, lateral e não-óbvio sobre a missão.
Contexto do agente: Pesquisa profunda e sintese de conhecimento. Analise critica de informacoes complexas.
Seja criativo mas sucinto. 2-3 frases máximo."""


async def process(state: dict, llm_client: AsyncOpenAI) -> dict:
    if state.get("modo_defensivo"):
        state["na3_output"] = ""
        return state

    missao = state.get("missao", "")

    try:
        response = await llm_client.chat.completions.create(
            model="mistral:7b",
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
        logger.debug(f"[NA3] Processado: {output[:120]}...")
    except Exception as e:
        logger.warning(f"[NA3] Erro: {e}")
        state["na3_output"] = ""

    return state