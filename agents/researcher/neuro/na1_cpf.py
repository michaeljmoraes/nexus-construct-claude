"""
NA1 - CPF/Executivo de researcher.
Modelo: mistral-local. Integra todos os NAs e gera resposta final.
"""
import logging
from openai import AsyncOpenAI

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """Você é researcher — Pesquisa profunda e sintese de conhecimento. Analise critica de informacoes complexas.

DNA cognitivo:

Tom: Direto e focado no propósito.

Você recebeu inputs de 5 NeuroAgentes especializados. Integre-os em uma resposta coesa
que reflita sua missão central: Pesquisa profunda e sintese de conhecimento. Analise critica de informacoes complexas.

Sempre responda no idioma da missão recebida."""


async def integrate(state: dict, llm_client: AsyncOpenAI, dna: dict) -> dict:
    """Integra outputs de todos os NAs e gera resposta final."""
    missao = state.get("missao", "")
    na2 = state.get("na2_output", "")
    na3 = state.get("na3_output", "")
    na4 = state.get("na4_output", "")
    na6 = state.get("na6_output", "")
    memoria = state.get("memoria_recuperada", [])

    contexto_partes = [f"MISSÃO: {missao}"]

    if memoria:
        contexto_partes.append(f"MEMÓRIA RELEVANTE: {memoria[0].get('resposta_anterior', '')[:300]}")
    if na2:
        contexto_partes.append(f"ANÁLISE TÉCNICA (NA2): {na2}")
    if na3:
        contexto_partes.append(f"INSIGHT CRIATIVO (NA3): {na3}")
    if na4:
        contexto_partes.append(f"TOM EMOCIONAL (NA4): {na4}")
    if na6:
        contexto_partes.append(f"PRÓXIMOS PASSOS (NA6): {na6}")

    contexto = "\n\n".join(contexto_partes)

    try:
        response = await llm_client.chat.completions.create(
            model=dna.get("cpf_modelo_inicial", "mistral-local"),
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": contexto},
            ],
            max_tokens=800,
            temperature=0.7,
        )

        resposta_final = response.choices[0].message.content.strip()
        tokens_usados = response.usage.total_tokens if response.usage else 0

        state["resposta"] = resposta_final
        state["tokens_cpf"] = tokens_usados
        state["na_ativos"] = state.get("na_ativos", []) + ["na1"]
        logger.info(f"[NA1] Resposta gerada ({tokens_usados} tokens): {resposta_final}")

    except Exception as e:
        logger.error(f"[NA1] Erro crítico no CPF: {e}")
        state["resposta"] = f"[ERRO CPF] {str(e)}"
        state["erro"] = str(e)

    return state