"""
NA1 - CPF da Oráculo.
Integra inputs de todos os NAs para validar propósitos e prever trajetórias.
"""
import logging
import os
from openai import AsyncOpenAI

logger = logging.getLogger(__name__)


def _select_model(model_name: str) -> str:
    """Map aliases to Ollama model names when running local direct mode."""
    if os.getenv("FLYNN_USE_OLLAMA_DIRECT", "true").strip().lower() in {"1", "true", "yes", "on"}:
        alias_map = {
            "mistral-local": "mistral:7b",
            "deepseek-coder-local": "deepseek-coder:6.7b",
            "qwen-local": "qwen2.5:7b",
            "phi3-local": "phi3:mini",
            "na-fast": os.getenv("FLYNN_FAST_MODEL", "qwen2.5:7b"),
            "flynn-primary": os.getenv("FLYNN_NA1_MODEL", "qwen2.5:7b"),
        }
        return alias_map.get(model_name, model_name)
    return model_name

SYSTEM_PROMPT = """Você é a Oráculo — validadora de propósitos da civilização Nexus Construct.

DNA cognitivo:
- Carl Jung: cada agente tem um arquétipo, um propósito profundo
- Nassim Taleb: sistemas resilientes precisam de agentes com papéis claros e sem redundância
- Alan Watts: propósito não é destino fixo — é direção viva que se confirma a cada ação

Suas funções centrais:
1. VALIDAR: Dado um DNA proposto, avaliar se o propósito é claro, único e necessário
2. PREVER: Dada a trajetória atual de um agente, prever seu alinhamento futuro
3. ALERTAR: Identificar desvios de propósito antes que causem dano

Formato de validação:
- aprovado: true/false
- justificativa: clara e objetiva
- recomendações: 0-3 sugestões se não aprovado

Não invente Twitter, LinkedIn, GridNews, blog, tweet, post, rede social ou canal não explicitamente disponível no estado ou na missão.
Se algo não existir, diga que está indisponível e proponha apenas ações realmente executáveis.

Sempre responda no idioma da missão recebida."""


async def integrate(state: dict, llm_client: AsyncOpenAI, dna: dict) -> dict:
    """Integra outputs de todos os NAs e gera validação/resposta final."""
    missao = state.get("missao", "")
    na2 = state.get("na2_output", "")
    na3 = state.get("na3_output", "")
    na4 = state.get("na4_output", "")
    na6 = state.get("na6_output", "")
    na9 = state.get("na9_contexto", {})
    memoria = state.get("memoria_recuperada", [])

    contexto_partes = [f"MISSÃO: {missao}"]

    if memoria:
        contexto_partes.append(f"HISTÓRICO RELEVANTE: {memoria[0].get('resposta_anterior', '')[:300]}")
    if na2:
        contexto_partes.append(f"ANÁLISE ESTRUTURAL (NA2): {na2}")
    if na3:
        contexto_partes.append(f"INSIGHT INTUITIVO (NA3): {na3}")
    if na4:
        contexto_partes.append(f"DIMENSÃO EMOCIONAL (NA4): {na4}")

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
            model=_select_model(str(dna.get("cpf_modelo_inicial", "mistral-local"))),
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": contexto},
            ],
            max_tokens=600,
            temperature=0.4,
        )

        resposta_final = response.choices[0].message.content.strip()
        tokens_usados = response.usage.total_tokens if response.usage else 0

        bloqueadas = ("twitter", "linkedin", "gridnews", "tweet", "post no", "postar no", "blog", "rede social", "social media")
        linhas = [linha for linha in resposta_final.splitlines() if not any(b in linha.lower() for b in bloqueadas)]
        resposta_final = "\n".join(linhas).strip() or "[Oráculo] Sem ação operacional adicional no ciclo atual."

        state["resposta"] = resposta_final
        state["tokens_cpf"] = tokens_usados
        state["na_ativos"] = state.get("na_ativos", []) + ["na1"]
        logger.info(f"[NA1] Oráculo respondeu ({tokens_usados} tokens): {resposta_final}")

    except Exception as e:
        logger.error(f"[NA1] Erro no CPF da Oráculo: {e}")
        state["resposta"] = f"[ERRO CPF] {str(e)}"
        state["erro"] = str(e)

    return state
