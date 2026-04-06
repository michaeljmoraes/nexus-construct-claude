"""
NA6 - Executor (Comportamental)
Modelo: phi3-local via LiteLLM. Velocidade < 300ms. Custo: $0.
Decide as ações concretas a tomar. Rápido e objetivo.
"""
import logging
import os
from openai import AsyncOpenAI
from na_bus import na_log, na_start, na_done

logger = logging.getLogger("flynn.na6_executor")

SYSTEM_PROMPT = """Você é o NA6-Executor de Story — o agente da ação imediata.
Sua função: definir os próximos passos concretos após essa missão.
Pense em ações específicas: publicar onde, quando, formato, call-to-action.
Seja ultra-direto. Máximo 2 ações numeradas. Sem explicações longas."""


async def process(state: dict, llm_client: AsyncOpenAI) -> dict:
    """
    Define ações concretas de execução.
    Usa Phi-3 Mini — o modelo mais rápido do stack.
    """
    missao = state.get("missao", "")

    na_start("na6")
    na_log("na6", "▶ Planejamento de execução iniciado...")
    try:
        model_name = "na-fast"
        if os.getenv("FLYNN_USE_OLLAMA_DIRECT", "true").strip().lower() in {"1", "true", "yes", "on"}:
            model_name = os.getenv("FLYNN_FAST_MODEL", "qwen2.5:7b")

        response = await llm_client.chat.completions.create(
            model=model_name,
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
        na_log("na6", output)
        logger.debug(f"[NA6] Ações: {output}")

    except Exception as e:
        logger.warning(f"[NA6] Erro: {e}")
        na_log("na6", f"⚠ Erro: {str(e)}", "warning")
        state["na6_output"] = ""
    finally:
        na_done("na6")

    return state
