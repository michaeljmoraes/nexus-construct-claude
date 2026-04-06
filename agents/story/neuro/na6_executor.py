"""
NA6 - Executor (Comportamental)
Modelo: phi3:mini via Ollama. Decide ações concretas.
"""
import logging
from openai import AsyncOpenAI

logger = logging.getLogger("story.na6_executor")

SYSTEM_PROMPT = """Você é o NA6-Executor de Story — o agente da ação imediata.
Sua função: definir os próximos passos concretos após essa missão.
Pense em ações específicas: publicar onde, quando, formato, call-to-action.
Seja ultra-direto. Máximo 2 ações numeradas. Sem explicações longas."""


async def process(state: dict, llm_client: AsyncOpenAI) -> dict:
    """
    Define ações concretas de execução.
    Usa Phi-3 Mini — o modelo mais rápido do stack.
    """
    missao = state.get("missao", "")

    try:
        response = await llm_client.chat.completions.create(
            model="phi3:mini",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"Missão: {missao}"},
            ],
            max_tokens=100,
            temperature=0.2,
        )
        output = response.choices[0].message.content.strip()
        state["na6_output"] = output
        state["na_ativos"] = state.get("na_ativos", []) + ["na6"]
        logger.debug(f"[NA6] Ações: {output[:120]}...")

    except Exception as e:
        logger.warning(f"[NA6] Erro: {e}")
        state["na6_output"] = ""

    return state
