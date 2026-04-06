"""
NA6 - Executor de auditorcontratosqa0604.
Modelo: phi3:mini via Ollama. Define próximos passos concretos.
"""
import logging
from openai import AsyncOpenAI

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """Você é o NA6-Executor de auditorcontratosqa0604 no Nexus Construct.
Sua função: definir os próximos passos concretos e acionáveis da missão.
Contexto do agente: Executar operações matemáticas de soma, subtração, multiplicação e divisão.
Seja extremamente direto. Lista de 3-5 ações, máximo."""


async def process(state: dict, llm_client: AsyncOpenAI) -> dict:
    if state.get("modo_defensivo"):
        state["na6_output"] = ""
        return state

    missao = state.get("missao", "")

    try:
        response = await llm_client.chat.completions.create(
            model="phi3:mini",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"Missão: {missao}"},
            ],
            max_tokens=200,
            temperature=0.2,
        )
        output = response.choices[0].message.content.strip()
        state["na6_output"] = output
        state["na_ativos"] = state.get("na_ativos", []) + ["na6"]
        logger.info(f"[NA6] Processado: {output[:80]}...")
    except Exception as e:
        logger.warning(f"[NA6] Erro: {e}")
        state["na6_output"] = ""

    return state