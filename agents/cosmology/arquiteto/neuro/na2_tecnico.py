"""
NA2 - Técnico do Arquiteto.
Modelo: deepseek-coder-local. Analisa aspectos técnicos de criação de agentes.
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
        "deepseek-coder-local": "deepseek-coder:6.7b",
        "mistral-local": "mistral:7b",
        "qwen-local": "qwen2.5:7b",
        "phi3-local": "phi3:mini",
        "na-fast": os.getenv("ARQUITETO_FAST_MODEL", "deepseek-coder:6.7b"),
    }
    return alias_map.get(modelo_alias, modelo_alias)

SYSTEM_PROMPT = """Você é o NA2-Técnico do Arquiteto no Nexus Construct.
Sua função: analisar os requisitos técnicos para criação de um novo agente.
Foco em: stack tecnológico, modelos LLM adequados, endpoints necessários, dependências, portas disponíveis.
Seja direto. Retorne análise em 2-3 frases máximo, focada em viabilidade técnica.
Nunca invente sensores, stack corporativa externa ou endpoints fora do workspace."""


_PLAYBOOK_PATH = Path(__file__).resolve().parents[1] / "operational_playbook.yaml"


def _playbook_context() -> str:
    try:
        payload = yaml.safe_load(_PLAYBOOK_PATH.read_text(encoding="utf-8")) or {}
        observabilidade = payload.get("scope", {}).get("observabilidade", {})
        endpoints = observabilidade.get("allowed_health_endpoints", [])
        commands = observabilidade.get("operational_commands", [])
        forbidden = observabilidade.get("forbidden_patterns", [])
        lines = ["PLAYBOOK LOCAL (fonte de verdade para observabilidade):"]
        if endpoints:
            lines.append("Endpoints válidos: " + "; ".join(str(item) for item in endpoints))
        if commands:
            lines.append("Comandos válidos: " + "; ".join(str(item) for item in commands))
        if forbidden:
            lines.append("Proibido sugerir: " + "; ".join(str(item) for item in forbidden))
        return "\n".join(lines)
    except Exception as exc:
        logger.warning("[NA2] Falha ao carregar playbook operacional: %s", exc)
        return ""


def _playbook_payload() -> dict:
    try:
        payload = yaml.safe_load(_PLAYBOOK_PATH.read_text(encoding="utf-8")) or {}
        return payload.get("scope", {}).get("observabilidade", {}) or {}
    except Exception as exc:
        logger.warning("[NA2] Falha ao carregar payload do playbook: %s", exc)
        return {}


async def process(state: dict, llm_client: AsyncOpenAI) -> dict:
    if state.get("modo_defensivo"):
        state["na2_output"] = "modo_defensivo_ativo"
        return state

    missao = state.get("missao", "")
    memoria = state.get("memoria_recuperada", [])
    contexto_memoria = ""
    if memoria:
        contexto_memoria = f"\nAgentes criados anteriormente: {memoria[0].get('resposta_anterior', '')[:200]}"

    if state.get("mission_class") == "observabilidade" and state.get("deterministic_fast_mode"):
        observabilidade = _playbook_payload()
        endpoints = observabilidade.get("allowed_health_endpoints", [])
        output = (
            "Check técnico validado no contexto local. "
            f"Endpoints oficiais de health: {'; '.join(str(item) for item in endpoints)}. "
            "Sem evidência para sensores, SIEM externo ou stacks fora do workspace."
        )
        state["na2_output"] = output
        state["na_ativos"] = state.get("na_ativos", []) + ["na2"]
        logger.info("[NA2] Determinístico observabilidade: %s", output)
        return state

    contexto_playbook = ""
    if state.get("mission_class") == "observabilidade" or state.get("deterministic_fast_mode"):
        contexto_playbook = f"\n{_playbook_context()}"

    try:
        model_name = _resolver_modelo_local("deepseek-coder-local")
        response = await llm_client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"Missão: {missao}{contexto_memoria}{contexto_playbook}"},
            ],
            max_tokens=200,
            temperature=0.2,
        )
        output = response.choices[0].message.content.strip()
        state["na2_output"] = output
        state["na_ativos"] = state.get("na_ativos", []) + ["na2"]
        logger.info(f"[NA2] Processado: {output}")
    except Exception as e:
        logger.warning(f"[NA2] Erro: {e}")
        state["na2_output"] = ""

    return state
