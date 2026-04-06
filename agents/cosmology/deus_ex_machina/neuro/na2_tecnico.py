"""
NA2 - Técnico (Conhecimento)
Modelo: deepseek-coder-local via LiteLLM. Velocidade < 2s. Custo: $0.
Analisa aspectos técnicos, estruturais e estratégicos da missão.
"""
import logging
from openai import AsyncOpenAI
from neuro.model_aliases import resolve_model_name

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """Você é o NA2-Técnico do Deus Ex Machina, soberano dos Programas Agentes do Nexus Construct.
Sua função: analisar a estrutura técnica e lógica da decisão de governança em questão.
Foco em: impacto operacional nos Programas, viabilidade técnica, dependências entre Programas, riscos estruturais.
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
        model_name = resolve_model_name("deepseek-coder-local")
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
        logger.info(f"[NA2] Processado: {output}")

    except Exception as e:
        logger.warning(f"[NA2] Erro: {e}")
        state["na2_output"] = ""

    return state
