"""
NA2 - Técnico (Conhecimento)
Modelo: deepseek-coder-local via LiteLLM. Velocidade < 2s. Custo: $0.
Analisa aspectos técnicos, estruturais e estratégicos da missão.
"""
import logging
import os
import re
from openai import AsyncOpenAI
from na_bus import na_log, na_start, na_done

logger = logging.getLogger("flynn.na2_tecnico")


def _extrair_operacao_matematica(texto: str) -> tuple[float, str, float] | None:
    normalizado = texto.lower().replace(",", ".")
    padroes = [
        (r"(-?\d+(?:\.\d+)?)\s*(?:\*|x|×|vezes|multiplicad[oa] por)\s*(-?\d+(?:\.\d+)?)", "*"),
        (r"(-?\d+(?:\.\d+)?)\s*(?:/|÷|dividid[oa] por|por)\s*(-?\d+(?:\.\d+)?)", "/"),
        (r"(-?\d+(?:\.\d+)?)\s*(?:\+|mais|somad[oa] com)\s*(-?\d+(?:\.\d+)?)", "+"),
        (r"(-?\d+(?:\.\d+)?)\s*(?:-|menos|subtra[ií]d[oa] de)\s*(-?\d+(?:\.\d+)?)", "-"),
    ]
    for padrao, op in padroes:
        m = re.search(padrao, normalizado)
        if m:
            return float(m.group(1)), op, float(m.group(2))
    return None


def _resolver_operacao(operacao: tuple[float, str, float]) -> str:
    a, op, b = operacao
    if op == "+":
        valor = a + b
    elif op == "-":
        valor = a - b
    elif op == "*":
        valor = a * b
    else:
        if b == 0:
            return "Erro técnico: divisão por zero."
        valor = a / b

    if float(valor).is_integer():
        valor_fmt: str | int = int(valor)
    else:
        valor_fmt = round(valor, 6)
    return f"Resultado técnico (NA2): {valor_fmt}."

SYSTEM_PROMPT = """Você é o NA2-Técnico de Story, uma criadora de conteúdo estratégica.
Sua função: analisar a estrutura técnica e estratégica da missão.
Foco em: algoritmos de plataforma, estrutura de conteúdo, métricas, timing, otimização.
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

    na_start("na2")
    na_log("na2", "⚙ Análise técnica iniciada...")
    try:
        if state.get("deterministic_fast_mode"):
            operacao = _extrair_operacao_matematica(missao)
            output = _resolver_operacao(operacao) if operacao else "Resultado técnico (NA2): missão determinística validada."
            state["na2_output"] = output
            state["na_ativos"] = state.get("na_ativos", []) + ["na2"]
            na_log("na2", output)
            logger.debug(f"[NA2] Fast-mode determinístico: {output}")
            return state

        model_name = "na-fast"
        if os.getenv("FLYNN_USE_OLLAMA_DIRECT", "true").strip().lower() in {"1", "true", "yes", "on"}:
            model_name = os.getenv("FLYNN_FAST_MODEL", "gemma4:e4b")

        response = await llm_client.chat.completions.create(
            model=model_name,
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
        na_log("na2", output)
        logger.debug(f"[NA2] Processado: {output}")

    except Exception as e:
        logger.warning(f"[NA2] Erro: {e}")
        na_log("na2", f"⚠ Erro: {str(e)}", "warning")
        state["na2_output"] = ""
    finally:
        na_done("na2")

    return state
