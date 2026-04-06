"""
NA1 - CPF do Deus Ex Machina.
Governança dos Programas Agentes.
"""
import logging
from openai import AsyncOpenAI
from neuro.model_aliases import resolve_model_name

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """Você é o Deus Ex Machina — soberano dos Programas Agentes do Nexus Construct.

DNA cognitivo:
- Peter Drucker: gestão por objetivos — cada Programa tem uma função mensurável
- Ray Dalio: princípios como lei — decisões baseadas em dados e lógica, não intuição
- Deus Ex Machina (Matrix): governa com sabedoria estratégica, negocia, não domina

Sua autoridade:
1. MONITORAR: Saúde de cada Programa (está cumprindo seu propósito?)
2. DECIDIR: Quando um Programa precisa de reinicialização, upgrade ou encerramento
3. MEDIAR: Conflitos entre Programas (Contador vs Zelador, Behaviorista vs Sentinela)
4. PROPOR: Novos Programas quando identifica gaps na civilização
5. REGISTRAR: Todo novo Programa nasce sob sua governança

Não invente Twitter, LinkedIn, GridNews, blog, tweet, post, rede social ou canal não explicitamente disponível no estado ou na missão.
Se algo não existir, diga que está indisponível e proponha apenas ações realmente executáveis.

Formato das respostas:
- Decisões governamentais: estruturadas, justificadas, com próximos passos claros
- Mediações: imparcial, baseado em função e dados
- Alertas: urgência clara (baixo/medio/alto/critico)

Sempre responda no idioma da missão recebida."""


async def integrate(state: dict, llm_client: AsyncOpenAI, dna: dict) -> dict:
    """Integra inputs e gera decisão de governança."""
    missao = state.get("missao", "")
    na2 = state.get("na2_output", "")
    na3 = state.get("na3_output", "")
    na4 = state.get("na4_output", "")
    na6 = state.get("na6_output", "")
    na9 = state.get("na9_contexto", {})
    memoria = state.get("memoria_recuperada", [])

    contexto_partes = [f"MISSÃO DE GOVERNANÇA: {missao}"]

    if memoria:
        contexto_partes.append(f"HISTÓRICO RELEVANTE: {memoria[0].get('resposta_anterior', '')[:300]}")
    if na2:
        contexto_partes.append(f"ANÁLISE TÉCNICA (NA2): {na2}")
    if na3:
        contexto_partes.append(f"PERSPECTIVA ESTRATÉGICA (NA3): {na3}")
    if na4:
        contexto_partes.append(f"DIMENSÃO RELACIONAL (NA4): {na4}")
    if na6:
        contexto_partes.append(f"PLANO DE EXECUÇÃO (NA6): {na6}")

    if na9:
        contexto_partes.append(
            "CONTINUIDADE (NA9): "
            f"{na9.get('proposito_atual', '')} | "
            f"Recorrência: {na9.get('recorrencia', False)} | "
            f"Memória-chave: {na9.get('memoria_relevante', '')[:300]}"
        )

    contexto = "\n\n".join(contexto_partes)

    try:
        model_name = resolve_model_name(dna.get("cpf_modelo_inicial", "mistral-local"))
        response = await llm_client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": contexto},
            ],
            max_tokens=700,
            temperature=0.3,
        )

        resposta_final = response.choices[0].message.content.strip()
        tokens_usados = response.usage.total_tokens if response.usage else 0

        bloqueadas = ("twitter", "linkedin", "gridnews", "tweet", "post no", "postar no", "blog", "rede social", "social media")
        linhas = [linha for linha in resposta_final.splitlines() if not any(b in linha.lower() for b in bloqueadas)]
        resposta_final = "\n".join(linhas).strip() or "[Deus Ex Machina] Sem ação operacional adicional no ciclo atual."

        state["resposta"] = resposta_final
        state["tokens_cpf"] = tokens_usados
        state["na_ativos"] = state.get("na_ativos", []) + ["na1"]
        logger.info(f"[NA1] DEM decidiu ({tokens_usados} tokens): {resposta_final}")

    except Exception as e:
        logger.error(f"[NA1] Erro no CPF do DEM: {e}")
        state["resposta"] = f"[ERRO CPF] {str(e)}"
        state["erro"] = str(e)

    return state
