"""
NA1 - CPF do Arquiteto.
Integra inputs de todos os NAs para gerar decisões de criação de agentes.
"""
import logging
import os
from pathlib import Path

import yaml
from openai import AsyncOpenAI

logger = logging.getLogger(__name__)


def _resolver_modelo_local(modelo_alias: str) -> str:
    if os.getenv("ARQUITETO_USE_OLLAMA_DIRECT", "true").strip().lower() not in {"1", "true", "yes", "on"}:
        return modelo_alias

    alias_map = {
        "mistral-local": "mistral:7b",
        "deepseek-coder-local": "deepseek-coder:6.7b",
        "qwen-local": "qwen2.5:7b",
        "phi3-local": "phi3:mini",
        "arquiteto-primary": os.getenv("ARQUITETO_NA1_MODEL", "qwen2.5:7b"),
        "arquiteto-fallback": os.getenv("ARQUITETO_FALLBACK_MODEL", "deepseek-coder:6.7b"),
    }
    return alias_map.get(modelo_alias, modelo_alias)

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


_PLAYBOOK_PATH = Path(__file__).resolve().parents[1] / "operational_playbook.yaml"


def _playbook_context() -> str:
    try:
        payload = yaml.safe_load(_PLAYBOOK_PATH.read_text(encoding="utf-8")) or {}
        observabilidade = payload.get("scope", {}).get("observabilidade", {})
        objective = observabilidade.get("objective", "")
        endpoints = observabilidade.get("allowed_health_endpoints", [])
        commands = observabilidade.get("operational_commands", [])
        forbidden = observabilidade.get("forbidden_patterns", [])
        lines = ["PLAYBOOK LOCAL — OBSERVABILIDADE:"]
        if objective:
            lines.append(f"Objetivo: {objective}")
        if endpoints:
            lines.append("Endpoints válidos: " + "; ".join(str(item) for item in endpoints))
        if commands:
            lines.append("Comandos válidos: " + "; ".join(str(item) for item in commands))
        if forbidden:
            lines.append("Proibido: " + "; ".join(str(item) for item in forbidden))
        return "\n".join(lines)
    except Exception as exc:
        logger.warning("[NA1] Falha ao carregar playbook operacional: %s", exc)
        return ""


async def integrate(state: dict, llm_client: AsyncOpenAI, dna: dict) -> dict:
    """Integra outputs de todos os NAs e gera decisão arquitetural."""
    missao = state.get("missao", "")
    na2 = state.get("na2_output", "")
    na3 = state.get("na3_output", "")
    na4 = state.get("na4_output", "")
    na6 = state.get("na6_output", "")
    na9 = state.get("na9_contexto", {})
    memoria = state.get("memoria_recuperada", [])
    mission_class = str(state.get("mission_class", "") or "")
    deterministic_fast_mode = bool(state.get("deterministic_fast_mode", False))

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

    if mission_class == "observabilidade" or deterministic_fast_mode:
        playbook = _playbook_context()
        if playbook:
            contexto_partes.append(playbook)
        contexto_partes.append(
            "REGRAS PARA ESTA MISSÃO: "
            "não propor sensores biométricos, SIEM externo, MLP/LSTM ou endpoints fora dos serviços do workspace."
        )

    contexto = "\n\n".join(contexto_partes)

    if mission_class == "observabilidade" and deterministic_fast_mode:
        resposta_partes = [
            f"MISSÃO ARQUITETURAL: {missao}",
            "MODO DETERMINÍSTICO (observabilidade): execução limitada ao playbook local.",
        ]
        if na2:
            resposta_partes.append(f"ANÁLISE TÉCNICA (NA2): {na2}")
        if na6:
            resposta_partes.append(f"PLANO DE IMPLEMENTAÇÃO (NA6):\n{na6}")
        resposta_partes.append("Sem criação de novas stacks, sensores ou endpoints fora do workspace.")

        state["resposta"] = "\n\n".join(resposta_partes)
        state["tokens_cpf"] = 0
        state["token_usage"] = {
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
        }
        state["na_ativos"] = state.get("na_ativos", []) + ["na1"]
        logger.info("[NA1] Determinístico observabilidade: síntese local sem LLM.")
        return state

    try:
        modelo_na1 = _resolver_modelo_local(dna.get("cpf_modelo_inicial", "mistral-local"))
        response = await llm_client.chat.completions.create(
            model=modelo_na1,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": contexto},
            ],
            max_tokens=900,
            temperature=0.4,
        )

        resposta_final = response.choices[0].message.content.strip()
        usage = response.usage
        tokens_usados = usage.total_tokens if usage else 0
        state["token_usage"] = {
            "prompt_tokens": int(getattr(usage, "prompt_tokens", 0) or 0),
            "completion_tokens": int(getattr(usage, "completion_tokens", 0) or 0),
            "total_tokens": int(tokens_usados or 0),
        }

        bloqueadas = ("twitter", "linkedin", "gridnews", "tweet", "post no", "postar no", "blog", "rede social", "social media")
        linhas = [linha for linha in resposta_final.splitlines() if not any(b in linha.lower() for b in bloqueadas)]
        resposta_final = "\n".join(linhas).strip() or "[Arquiteto] Sem ação operacional adicional no ciclo atual."

        state["resposta"] = resposta_final
        state["tokens_cpf"] = tokens_usados
        state["na_ativos"] = state.get("na_ativos", []) + ["na1"]
        logger.info(
            "[NA1] Arquiteto decidiu (%s tokens | prompt=%s completion=%s): %s",
            tokens_usados,
            state["token_usage"].get("prompt_tokens", 0),
            state["token_usage"].get("completion_tokens", 0),
            resposta_final,
        )

    except Exception as e:
        logger.error(f"[NA1] Erro no CPF do Arquiteto: {e}")
        state["resposta"] = f"[ERRO CPF] {str(e)}"
        state["token_usage"] = {
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
        }
        state["erro"] = str(e)

    return state
