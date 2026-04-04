"""
NA4 - Emocional do Arquiteto.
Modelo: qwen-local. Avalia fit cultural e relacional do agente proposto.
"""
import logging
import os
from openai import AsyncOpenAI

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """Você é o NA4-Emocional do Arquiteto no Nexus Construct.
Sua função: avaliar o fit cultural e relacional do agente proposto com a civilização existente.
Foco em: como este agente vai interagir com outros agentes, possíveis conflitos, sinergia.
Seja empático mas objetivo. 2-3 frases máximo."""




def _resolver_modelo_local(modelo_alias: str) -> str:
    if os.getenv("ARQUITETO_USE_OLLAMA_DIRECT", "true").strip().lower() not in {"1", "true", "yes", "on"}:
        return modelo_alias

    alias_map = {
        "qwen-local": "qwen2.5:7b",
        "mistral-local": "mistral:7b",
        "deepseek-coder-local": "deepseek-coder:6.7b",
        "phi3-local": "phi3:mini",
        "na-fast": os.getenv("ARQUITETO_FAST_MODEL", "qwen2.5:7b"),
    }
    return alias_map.get(modelo_alias, modelo_alias)


async def process(state: dict, llm_client: AsyncOpenAI, qe_nivel: str = "medio") -> dict:
    if state.get("modo_defensivo") or qe_nivel == "baixo":
        state["na4_output"] = ""
        return state

    missao = state.get("missao", "")

    try:
        model_name = _resolver_modelo_local("qwen-local")
        response = await llm_client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"Agente proposto: {missao}"},
            ],
            max_tokens=200,
            temperature=0.6,
        )
        output = response.choices[0].message.content.strip()
        state["na4_output"] = output
        state["na_ativos"] = state.get("na_ativos", []) + ["na4"]
        logger.info(f"[NA4] Processado: {output}")
    except Exception as e:
        logger.warning(f"[NA4] Erro: {e}")
        state["na4_output"] = ""

    return state
