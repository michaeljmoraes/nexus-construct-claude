"""
NA6 - Executor (Comportamental)
Modelo: phi3-local via LiteLLM. Velocidade < 300ms. Custo: $0.
Decide as ações concretas a tomar. Rápido e objetivo.
"""
import logging
import os
from openai import AsyncOpenAI

logger = logging.getLogger(__name__)


def _select_model(model_name: str) -> str:
    """Map aliases to Ollama model names when running local direct mode."""
    if os.getenv("FLYNN_USE_OLLAMA_DIRECT", "true").strip().lower() in {"1", "true", "yes", "on"}:
        alias_map = {
            "mistral-local": "mistral:7b",
            "deepseek-coder-local": "deepseek-coder:6.7b",
            "qwen-local": "qwen2.5:7b",
            "phi3-local": "phi3:mini",
            "na-fast": os.getenv("FLYNN_FAST_MODEL", "qwen2.5:7b"),
        }
        return alias_map.get(model_name, model_name)
    return model_name

SYSTEM_PROMPT = """Você é o NA6-Executor da Oráculo — o agente da ação imediata pós-validação.
Sua função: definir os próximos passos concretos após validar ou rejeitar um propósito.
Pense em ações específicas: notificar quem, registrar onde, escalar para o DEM ou não.
Seja ultra-direto. Máximo 2 ações numeradas. Sem explicações longas."""


async def process(state: dict, llm_client: AsyncOpenAI) -> dict:
    """
    Define ações concretas de execução.
    Usa Phi-3 Mini — o modelo mais rápido do stack.
    """
    missao = state.get("missao", "")

    try:
        response = await llm_client.chat.completions.create(
            model=_select_model("phi3-local"),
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
