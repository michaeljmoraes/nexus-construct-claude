"""
NA6 - Executor do Arquiteto.
Modelo: phi3-local. Rápido. Define os próximos passos concretos de implementação.
"""
import logging
import os
from pathlib import Path

import yaml
from openai import AsyncOpenAI

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """Você é o NA6-Executor do Arquiteto no Nexus Construct.
Sua função: definir os próximos passos concretos para criar ou modificar um agente.
Foco em: sequência de ações, arquivos a criar, comandos a executar.
Seja extremamente direto. Lista de 3-5 ações concretas, máximo.
Não invente infraestrutura externa; use apenas comandos e endpoints válidos no contexto local."""


_PLAYBOOK_PATH = Path(__file__).resolve().parents[1] / "operational_playbook.yaml"


def _playbook_context() -> str:
    try:
        payload = yaml.safe_load(_PLAYBOOK_PATH.read_text(encoding="utf-8")) or {}
        observabilidade = payload.get("scope", {}).get("observabilidade", {})
        endpoints = observabilidade.get("allowed_health_endpoints", [])
        commands = observabilidade.get("operational_commands", [])
        contract = observabilidade.get("response_contract", {})
        fallback = contract.get("fallback_when_missing_context", "")
        lines = ["PLAYBOOK LOCAL (execução observabilidade):"]
        if endpoints:
            lines.append("Endpoints válidos: " + "; ".join(str(item) for item in endpoints))
        if commands:
            lines.append("Comandos válidos: " + "; ".join(str(item) for item in commands))
        if fallback:
            lines.append("Fallback obrigatório: " + str(fallback))
        return "\n".join(lines)
    except Exception as exc:
        logger.warning("[NA6] Falha ao carregar playbook operacional: %s", exc)
        return ""


def _playbook_payload() -> dict:
    try:
        payload = yaml.safe_load(_PLAYBOOK_PATH.read_text(encoding="utf-8")) or {}
        return payload.get("scope", {}).get("observabilidade", {}) or {}
    except Exception as exc:
        logger.warning("[NA6] Falha ao carregar payload do playbook: %s", exc)
        return {}




def _resolver_modelo_local(modelo_alias: str) -> str:
    if os.getenv("ARQUITETO_USE_OLLAMA_DIRECT", "true").strip().lower() not in {"1", "true", "yes", "on"}:
        return modelo_alias

    alias_map = {
        "phi3-local": "phi3:mini",
        "mistral-local": "mistral:7b",
        "deepseek-coder-local": "deepseek-coder:6.7b",
        "qwen-local": "qwen2.5:7b",
        "na-fast": os.getenv("ARQUITETO_FAST_MODEL", "phi3:mini"),
    }
    return alias_map.get(modelo_alias, modelo_alias)


async def process(state: dict, llm_client: AsyncOpenAI) -> dict:
    if state.get("modo_defensivo"):
        state["na6_output"] = ""
        return state

    missao = state.get("missao", "")

    if state.get("mission_class") == "observabilidade" and state.get("deterministic_fast_mode"):
        observabilidade = _playbook_payload()
        commands = [str(item) for item in observabilidade.get("operational_commands", [])]
        steps = commands[:4]
        output_lines = ["Plano determinístico de observabilidade:"]
        for index, command in enumerate(steps, start=1):
            output_lines.append(f"{index}. Executar: {command}")
        output_lines.append("5. Registrar resultado e divergências sem criar novas stacks/endpoints.")
        output = "\n".join(output_lines)
        state["na6_output"] = output
        state["na_ativos"] = state.get("na_ativos", []) + ["na6"]
        logger.info("[NA6] Determinístico observabilidade: plano executável local gerado.")
        return state

    contexto_playbook = ""
    if state.get("mission_class") == "observabilidade" or state.get("deterministic_fast_mode"):
        contexto_playbook = f"\n{_playbook_context()}"

    try:
        model_name = _resolver_modelo_local("phi3-local")
        response = await llm_client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"Missão: {missao}{contexto_playbook}"},
            ],
            max_tokens=200,
            temperature=0.2,
        )
        output = response.choices[0].message.content.strip()
        state["na6_output"] = output
        state["na_ativos"] = state.get("na_ativos", []) + ["na6"]
        logger.info(f"[NA6] Processado: {output}")
    except Exception as e:
        logger.warning(f"[NA6] Erro: {e}")
        state["na6_output"] = ""

    return state
