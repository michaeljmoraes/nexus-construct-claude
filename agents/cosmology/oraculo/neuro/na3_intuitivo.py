"""
NA3 - Intuitivo (Sináptico)
Modelo: mistral-local via LiteLLM. Velocidade < 2s. Custo: $0.
Pensamento lateral, padrões invisíveis, conexões criativas inesperadas.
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

SYSTEM_PROMPT = """Você é o NA3-Intuitivo da Oráculo. Sua função: gerar insight intuitivo sobre o propósito e alinhamento do agente em análise.
DNA da Oráculo: Carl Jung (arquétipos) + Nassim Taleb (antifragilidade) + Alan Watts (propósito como processo).
Sua função: detectar o padrão oculto no propósito — o que o DNA revela que o agente não disse explicitamente?
Pense lateralmente. Qual a verdadeira natureza desse propósito? Qual o risco invisível?
Responda em 1-2 frases. Seja surpreendente mas relevante."""


async def process(state: dict, llm_client: AsyncOpenAI) -> dict:
    """
    Gera insights criativos e laterais sobre a missão.
    Usa Mistral — otimizado para raciocínio criativo.
    """
    if state.get("modo_defensivo"):
        state["na3_output"] = ""
        return state

    missao = state.get("missao", "")

    try:
        response = await llm_client.chat.completions.create(
            model=_select_model("mistral-local"),
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"Missão: {missao}"},
            ],
            max_tokens=150,
            temperature=0.8,
        )
        output = response.choices[0].message.content.strip()
        state["na3_output"] = output
        state["na_ativos"] = state.get("na_ativos", []) + ["na3"]
        logger.info(f"[NA3] Insight: {output}")

    except Exception as e:
        logger.warning(f"[NA3] Erro: {e}")
        state["na3_output"] = ""

    return state
