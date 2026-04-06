"""
NA1 - CPF/Executivo de calculadora.
Modelo: mistral:7b. Integra todos os NAs e gera resposta final.
"""
import logging
from openai import AsyncOpenAI

logger = logging.getLogger("calculadora.na1_cpf")

SYSTEM_PROMPT = """Você é calculadora — Executar operações matemáticas de soma, subtração, multiplicação e divisão.


Você recebeu inputs de NeuroAgentes especializados e do contexto de continuidade (NA9).
Integre-os em uma resposta coesa que reflita sua missão central: Executar operações matemáticas de soma, subtração, multiplicação e divisão.

Não invente Twitter, LinkedIn, GridNews, blog, tweet, post, rede social ou canal não explicitamente disponível no estado ou na missão.
Se algo não existir, diga que está indisponível e proponha apenas ações realmente executáveis.

Sempre responda no idioma da missão recebida."""


async def integrate(state: dict, llm_client: AsyncOpenAI, dna: dict) -> dict:
    """Integra outputs de todos os NAs e gera resposta final."""
    missao = state.get("missao", "")
    na2 = state.get("na2_output", "")
    na3 = state.get("na3_output", "")
    na4 = state.get("na4_output", "")
    na6 = state.get("na6_output", "")
    na9 = state.get("na9_contexto", {})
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

    if na9:
        contexto_partes.append(
            "CONTINUIDADE (NA9): "
            f"{na9.get('proposito_atual', '')} | "
            f"Recorrência: {na9.get('recorrencia', False)} | "
            f"Memória-chave: {na9.get('memoria_relevante', '')[:300]}"
        )

    contexto = "\n\n".join(contexto_partes)

    try:
        response = await llm_client.chat.completions.create(
            model=dna.get("cpf_modelo_inicial", "mistral:7b"),
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": contexto},
            ],
            max_tokens=800,
            temperature=0.7,
        )

        resposta_final = response.choices[0].message.content.strip()
        tokens_usados = response.usage.total_tokens if response.usage else 0
        prompt_tokens = response.usage.prompt_tokens if response.usage else 0
        completion_tokens = response.usage.completion_tokens if response.usage else 0

        bloqueadas = ("twitter", "linkedin", "gridnews", "tweet", "post no", "postar no", "blog", "rede social", "social media")
        linhas = [linha for linha in resposta_final.splitlines() if not any(b in linha.lower() for b in bloqueadas)]
        resposta_final = "\n".join(linhas).strip() or "[AGENTE] Sem ação operacional adicional no ciclo atual."

        state["resposta"] = resposta_final
        state["na1_output"] = resposta_final
        state["tokens_cpf"] = tokens_usados
        state["token_usage"] = {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": tokens_usados,
        }
        state["na_ativos"] = state.get("na_ativos", []) + ["na1"]
        logger.debug(f"[NA1] Resposta gerada ({tokens_usados} tokens): {resposta_final[:120]}...")

    except Exception as e:
        logger.error(f"[NA1] Erro crítico no CPF: {e}")
        state["resposta"] = f"[ERRO CPF] {str(e)}"
        state["erro"] = str(e)

    return state