"""
NA3 - Intuitivo do Arquiteto.
Modelo: mistral-local. Intuição sobre design e padrões de agentes.
"""
import logging
import os
from openai import AsyncOpenAI

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """Você é o NA3-Intuitivo do Arquiteto no Nexus Construct.
Sua função: gerar insight intuitivo sobre o design e propósito do agente sendo criado.
Foco em: fit cultural com a civilização, riscos de design, oportunidades não óbvias.
Seja criativo mas sucinto. 2-3 frases máximo."""




def _resolver_modelo_local(modelo_alias: str) -> str:
    if os.getenv("ARQUITETO_USE_OLLAMA_DIRECT", "true").strip().lower() not in {"1", "true", "yes", "on"}:
        return modelo_alias

    alias_map = {
        "mistral-local": "mistral:7b",
        "deepseek-coder-local": "deepseek-coder:6.7b",
        "qwen-local": "qwen2.5:7b",
        "phi3-local": "phi3:mini",
        "na-fast": os.getenv("ARQUITETO_FAST_MODEL", "qwen2.5:7b"),
    }
    return alias_map.get(modelo_alias, modelo_alias)


async def process(state: dict, llm_client: AsyncOpenAI) -> dict:
    if state.get("modo_defensivo"):
        state["na3_output"] = ""
        return state

    missao = state.get("missao", "")

    try:
        model_name = _resolver_modelo_local("mistral-local")
        response = await llm_client.chat.completions.create(
            model=model_name,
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
        logger.info(f"[NA3] Processado: {output}")
    except Exception as e:
        logger.warning(f"[NA3] Erro: {e}")
        state["na3_output"] = ""

    return state
