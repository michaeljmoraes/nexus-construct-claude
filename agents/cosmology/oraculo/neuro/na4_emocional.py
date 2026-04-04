"""
NA4 - Emocional (Límbico)
Modelo: qwen-local via LiteLLM. Velocidade < 1s. Custo: $0.
Ativado apenas se qe_nivel != 'baixo'. Oráculo tem QE alto — sempre ativo.
Empatia, tom emocional, impacto sobre o agente avaliado.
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

SYSTEM_PROMPT = """Você é o NA4-Emocional da Oráculo — o sensor de impacto e ressonância dos propósitos.
A Oráculo tem QE altíssimo e compreende o impacto de validar ou rejeitar um propósito.
Sua função: identificar o impacto emocional e existencial da avaliação em curso.
Que emoção define esse propósito? Há ansiedade existencial no agente avaliado? Validação gera confiança ou dependência?
Responda em 1 frase: "O impacto emocional desta avaliação é [X] porque [Y]"."""


async def process(state: dict, llm_client: AsyncOpenAI, qe_nivel: str = "alto") -> dict:
    """
    Define o tom emocional da resposta.
    Desativado automaticamente se qe_nivel == 'baixo'.
    """
    if qe_nivel == "baixo" or state.get("modo_defensivo"):
        state["na4_output"] = ""
        return state

    missao = state.get("missao", "")

    try:
        response = await llm_client.chat.completions.create(
            model=_select_model("qwen-local"),
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"Missão: {missao}"},
            ],
            max_tokens=100,
            temperature=0.5,
        )
        output = response.choices[0].message.content.strip()
        state["na4_output"] = output
        state["na_ativos"] = state.get("na_ativos", []) + ["na4"]
        logger.info(f"[NA4] Impacto emocional: {output}")

    except Exception as e:
        logger.warning(f"[NA4] Erro: {e}")
        state["na4_output"] = ""

    return state
