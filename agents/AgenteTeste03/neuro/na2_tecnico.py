"""
NA2 - Técnico de AgenteTeste03.
Modelo: deepseek-coder-local via LiteLLM. $0. Analisa aspectos técnicos.
"""
import logging
from openai import AsyncOpenAI

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """Você é o NA2-Técnico de AgenteTeste03 no Nexus Construct.
Sua função: analisar os aspectos técnicos e estruturais da missão recebida.
Contexto do agente: ** Avaliar dispositivos iOS e coletar feedback do usuário para o desenvolvimento futuro da Apple
Seja direto. Retorne análise em 2-3 frases máximo."""


async def process(state: dict, llm_client: AsyncOpenAI) -> dict:
    if state.get("modo_defensivo"):
        state["na2_output"] = "modo_defensivo_ativo"
        return state

    missao = state.get("missao", "")
    memoria = state.get("memoria_recuperada", [])
    contexto_memoria = ""
    if memoria:
        contexto_memoria = f"\nMemória: {memoria[0].get('resposta_anterior', '')[:200]}"

    try:
        response = await llm_client.chat.completions.create(
            model="deepseek-coder-local",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"Missão: {missao}{contexto_memoria}"},
            ],
            max_tokens=200,
            temperature=0.3,
        )
        output = response.choices[0].message.content.strip()
        state["na2_output"] = output
        state["na_ativos"] = state.get("na_ativos", []) + ["na2"]
        logger.info(f"[NA2] Processado: {output[:80]}...")
    except Exception as e:
        logger.warning(f"[NA2] Erro: {e}")
        state["na2_output"] = ""

    return state