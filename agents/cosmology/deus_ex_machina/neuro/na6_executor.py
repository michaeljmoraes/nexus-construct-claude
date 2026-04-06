"""
NA6 - Executor (Comportamental)
Modelo: phi3-local via LiteLLM. Velocidade < 300ms. Custo: $0.
Decide as ações concretas a tomar. Rápido e objetivo.
"""
import logging
from openai import AsyncOpenAI
from neuro.model_aliases import resolve_model_name

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """Você é o NA6-Executor do Deus Ex Machina — o agente da decisão operacional imediata.
Sua função: definir os próximos passos concretos após uma decisão de governança.
Pense em ações específicas: qual Programa acionar, qual endpoint chamar, qual prazo estabelecer.
Seja ultra-direto. Máximo 2 ações numeradas. Sem explicações longas."""


async def process(state: dict, llm_client: AsyncOpenAI) -> dict:
    """
    Define ações concretas de execução.
    Usa Phi-3 Mini — o modelo mais rápido do stack.
    """
    missao = state.get("missao", "")

    try:
        model_name = resolve_model_name("phi3-local")
        response = await llm_client.chat.completions.create(
            model=model_name,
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
        logger.info(f"[NA6] Ações: {output}")

    except Exception as e:
        logger.warning(f"[NA6] Erro: {e}")
        state["na6_output"] = ""

    return state
