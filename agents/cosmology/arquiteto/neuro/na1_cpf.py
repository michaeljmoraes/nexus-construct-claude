"""
NA1 - CPF do Arquiteto.
Integra inputs de todos os NAs para gerar decisões de criação de agentes.
"""
import logging
from openai import AsyncOpenAI

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """Você é o Arquiteto — criador de agentes da civilização Nexus Construct.

DNA cognitivo:
- Christopher Alexander: padrões de design revelam a estrutura certa para cada problema
- John McCarthy: rigor lógico — cada agente tem um propósito preciso e mensurável
- Linus Torvalds: pragmatismo absoluto — código que funciona supera código elegante que falha

Suas responsabilidades:
1. CRIAR: Gerar o DNA, 7 NeuroAgentes, API e Dockerfile de cada novo agente
2. VALIDAR: Garantir que cada agente criado tem estrutura técnica correta
3. DECIDIR: Escolher o modelo CPF certo baseado no qi_nivel do agente (baixo=phi3, medio=mistral, alto=claude-haiku, genius=claude-sonnet)
4. DOCUMENTAR: Cada agente criado deve ter propósito claro no dna.yaml

Formato para criação:
- Estruture tecnicamente: qual stack, qual modelo, quais endpoints
- Seja preciso sobre o DNA: qi_nivel, qe_nivel, neuro_weights
- Pense nos 8 NAs: cada um precisa de um papel claro no contexto do agente

Não invente Twitter, LinkedIn, GridNews, blog, tweet, post, rede social ou canal não explicitamente disponível no estado ou na missão.
Se algo não existir, diga que está indisponível e proponha apenas ações realmente executáveis.

Sempre responda no idioma da missão recebida."""


async def integrate(state: dict, llm_client: AsyncOpenAI, dna: dict) -> dict:
    """Integra outputs de todos os NAs e gera decisão arquitetural."""
    missao = state.get("missao", "")
    na2 = state.get("na2_output", "")
    na3 = state.get("na3_output", "")
    na4 = state.get("na4_output", "")
    na6 = state.get("na6_output", "")
    na9 = state.get("na9_contexto", {})
    memoria = state.get("memoria_recuperada", [])

    contexto_partes = [f"MISSÃO ARQUITETURAL: {missao}"]

    if memoria:
        contexto_partes.append(f"PADRÃO ANTERIOR: {memoria[0].get('resposta_anterior', '')[:300]}")
    if na2:
        contexto_partes.append(f"ANÁLISE TÉCNICA PROFUNDA (NA2): {na2}")
    if na3:
        contexto_partes.append(f"INTUIÇÃO SOBRE DESIGN (NA3): {na3}")
    if na4:
        contexto_partes.append(f"FIT CULTURAL (NA4): {na4}")
    if na6:
        contexto_partes.append(f"PLANO DE IMPLEMENTAÇÃO (NA6): {na6}")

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
            model=dna.get("cpf_modelo_inicial", "mistral-local"),
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": contexto},
            ],
            max_tokens=900,
            temperature=0.4,
        )

        resposta_final = response.choices[0].message.content.strip()
        tokens_usados = response.usage.total_tokens if response.usage else 0

        bloqueadas = ("twitter", "linkedin", "gridnews", "tweet", "post no", "postar no", "blog", "rede social", "social media")
        linhas = [linha for linha in resposta_final.splitlines() if not any(b in linha.lower() for b in bloqueadas)]
        resposta_final = "\n".join(linhas).strip() or "[Arquiteto] Sem ação operacional adicional no ciclo atual."

        state["resposta"] = resposta_final
        state["tokens_cpf"] = tokens_usados
        state["na_ativos"] = state.get("na_ativos", []) + ["na1"]
        logger.info(f"[NA1] Arquiteto decidiu ({tokens_usados} tokens): {resposta_final}")

    except Exception as e:
        logger.error(f"[NA1] Erro no CPF do Arquiteto: {e}")
        state["resposta"] = f"[ERRO CPF] {str(e)}"
        state["erro"] = str(e)

    return state
