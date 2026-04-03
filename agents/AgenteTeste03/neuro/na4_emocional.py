"""
NA4 - Emocional de AgenteTeste03.
Modelo: qwen-local via LiteLLM. $0. Apenas ativo se qe_nivel != baixo.
"""
import logging
from openai import AsyncOpenAI

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """Você é o NA4-Emocional de AgenteTeste03 no Nexus Construct.
Sua função: avaliar a dimensão emocional, relacional e cultural da missão.
Contexto do agente: ** Avaliar dispositivos iOS e coletar feedback do usuário para o desenvolvimento futuro da Apple
Seja empático mas objetivo. 2-3 frases máximo."""


async def process(state: dict, llm_client: AsyncOpenAI, qe_nivel: str = "medio") -> dict:
    if state.get("modo_defensivo") or qe_nivel == "baixo":
        state["na4_output"] = ""
        return state

    missao = state.get("missao", "")

    try:
        response = await llm_client.chat.completions.create(
            model="qwen-local",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"Missão: {missao}"},
            ],
            max_tokens=200,
            temperature=0.6,
        )
        output = response.choices[0].message.content.strip()
        state["na4_output"] = output
        state["na_ativos"] = state.get("na_ativos", []) + ["na4"]
        logger.info(f"[NA4] Processado: {output[:80]}...")
    except Exception as e:
        logger.warning(f"[NA4] Erro: {e}")
        state["na4_output"] = ""

    return state