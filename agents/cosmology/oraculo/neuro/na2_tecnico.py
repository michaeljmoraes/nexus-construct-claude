"""
NA2 - Técnico (Conhecimento)
Modelo: deepseek-coder-local via LiteLLM. Velocidade < 2s. Custo: $0.
Analisa aspectos técnicos, estruturais e estratégicos da missão.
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

SYSTEM_PROMPT = """Você é o NA2-Técnico da Oráculo, validadora de propósitos da civilização Nexus Construct.
Sua função: analisar a estrutura técnica e lógica do propósito ou trajetória em avaliação.
Foco em: coerência estrutural, unicidade do papel, alinhamento com a arquitetura da civilização, redundâncias.
Seja direto. Retorne análise em 2-3 frases máximo, focada em aspectos técnicos acionáveis."""


async def process(state: dict, llm_client: AsyncOpenAI) -> dict:
    """
    Analisa aspectos técnicos da missão.
    Usa DeepSeek Coder — otimizado para análise estruturada.
    """
    if state.get("modo_defensivo"):
        state["na2_output"] = "modo_defensivo_ativo"
        return state

    missao = state.get("missao", "")
    memoria = state.get("memoria_recuperada", [])
    contexto_memoria = ""
    if memoria:
        contexto_memoria = f"\nMemória relevante: {memoria[0].get('resposta_anterior', '')[:200]}"

    try:
        response = await llm_client.chat.completions.create(
            model=_select_model("deepseek-coder-local"),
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
        logger.info(f"[NA2] Processado: {output}")

    except Exception as e:
        logger.warning(f"[NA2] Erro: {e}")
        state["na2_output"] = ""

    return state
