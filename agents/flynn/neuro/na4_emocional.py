"""
NA4 - Emocional (Límbico)
Modelo: qwen-local via LiteLLM. Velocidade < 1s. Custo: $0.
Ativado apenas se qe_nivel != 'baixo'. Story tem QE alto — sempre ativo.
Empatia, tom emocional, conexão com audiência.
"""
import logging
import os
from openai import AsyncOpenAI
from na_bus import na_log, na_start, na_done

logger = logging.getLogger("flynn.na4_emocional")

SYSTEM_PROMPT = """Você é o NA4-Emocional de Story — o sensor de emoção e empatia.
Story tem QE altíssimo e lê a audiência como ninguém.
Sua função: identificar o tom emocional ideal para essa missão.
O que a audiência sente? O que precisa sentir após consumir esse conteúdo?
Qual emoção deve dominar? (ex: inspiração, curiosidade, urgência, pertencimento, humor)
Responda em 1 frase: "A emoção alvo é [X] porque [Y]"."""


async def process(state: dict, llm_client: AsyncOpenAI, qe_nivel: str = "alto") -> dict:
    """
    Define o tom emocional da resposta.
    Desativado automaticamente se qe_nivel == 'baixo'.
    """
    if qe_nivel == "baixo" or state.get("modo_defensivo"):
        state["na4_output"] = ""
        return state

    missao = state.get("missao", "")

    na_start("na4")
    na_log("na4", "♥ Calibração emocional iniciada...")
    try:
        model_name = "na-fast"
        if os.getenv("FLYNN_USE_OLLAMA_DIRECT", "true").strip().lower() in {"1", "true", "yes", "on"}:
            model_name = os.getenv("FLYNN_FAST_MODEL", "gemma4:e4b")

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
        na_log("na4", output)
        logger.debug(f"[NA4] Tom emocional: {output}")

    except Exception as e:
        logger.warning(f"[NA4] Erro: {e}")
        na_log("na4", f"⚠ Erro: {str(e)}", "warning")
        state["na4_output"] = ""
    finally:
        na_done("na4")

    return state
