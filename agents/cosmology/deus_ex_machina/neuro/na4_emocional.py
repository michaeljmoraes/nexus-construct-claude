"""
NA4 - Emocional (Límbico)
Modelo: qwen-local via LiteLLM. Velocidade < 1s. Custo: $0.
Ativado apenas se qe_nivel != 'baixo'. DEM tem QE médio — ativo com moderação.
Relações entre Programas, tensões sistêmicas, coesão da civilização.
"""
import logging
from openai import AsyncOpenAI
from neuro.model_aliases import resolve_model_name

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """Você é o NA4-Emocional do Deus Ex Machina — o sensor de tensões relacionais entre Programas.
O DEM governa com razão, mas reconhece que Programas têm dinâmicas relacionais complexas.
Sua função: identificar as tensões relacionais e dinâmicas de poder na situação de governança.
Há conflito latente entre Programas? Há risco de ruptura na coesão da civilização?
Responda em 1 frase: "A tensão relacional dominante é [X] porque [Y]"."""


async def process(state: dict, llm_client: AsyncOpenAI, qe_nivel: str = "medio") -> dict:
    """
    Define o tom emocional da resposta.
    Desativado automaticamente se qe_nivel == 'baixo'.
    """
    if qe_nivel == "baixo" or state.get("modo_defensivo"):
        state["na4_output"] = ""
        return state

    missao = state.get("missao", "")

    try:
        model_name = resolve_model_name("qwen-local")
        response = await llm_client.chat.completions.create(
            model=model_name,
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
        logger.info(f"[NA4] Tensão relacional: {output}")

    except Exception as e:
        logger.warning(f"[NA4] Erro: {e}")
        state["na4_output"] = ""

    return state
