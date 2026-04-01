"""
NA2 - Técnico do Arquiteto.
Modelo: deepseek-coder-local. Analisa aspectos técnicos de criação de agentes.
"""
import logging
from openai import AsyncOpenAI

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """Você é o NA2-Técnico do Arquiteto no Nexus Construct.
Sua função: analisar os requisitos técnicos para criação de um novo agente.
Foco em: stack tecnológico, modelos LLM adequados, endpoints necessários, dependências, portas disponíveis.
Seja direto. Retorne análise em 2-3 frases máximo, focada em viabilidade técnica."""


async def process(state: dict, llm_client: AsyncOpenAI) -> dict:
    if state.get("modo_defensivo"):
        state["na2_output"] = "modo_defensivo_ativo"
        return state

    missao = state.get("missao", "")
    memoria = state.get("memoria_recuperada", [])
    contexto_memoria = ""
    if memoria:
        contexto_memoria = f"\nAgentes criados anteriormente: {memoria[0].get('resposta_anterior', '')[:200]}"

    try:
        response = await llm_client.chat.completions.create(
            model="deepseek-coder-local",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"Missão: {missao}{contexto_memoria}"},
            ],
            max_tokens=200,
            temperature=0.2,
        )
        output = response.choices[0].message.content.strip()
        state["na2_output"] = output
        state["na_ativos"] = state.get("na_ativos", []) + ["na2"]
        logger.info(f"[NA2] Processado: {output[:80]}...")
    except Exception as e:
        logger.warning(f"[NA2] Erro: {e}")
        state["na2_output"] = ""

    return state
