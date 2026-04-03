#!/usr/bin/env python3
"""
nx_agent_digest.py — Digest rápido de atividade dos agentes para LLMs de baixa potência.
Uso: python nx_agent_digest.py [--agents zelador,flynn,story] [--format brief|json]

Gera um resumo conciso do estado atual do Nexus para injetar como contexto
comprimido em modelos menores (phi3:mini, mistral:7b).
"""
import argparse
import json
import os
import sys
import urllib.request
import urllib.error
from datetime import datetime


BASE_URLS = {
    "zelador":  os.getenv("ZELADOR_URL", "http://localhost:9002"),
    "arquiteto": os.getenv("ARQUITETO_URL", "http://localhost:8100"),
    "oraculo":  os.getenv("ORACULO_URL", "http://localhost:8101"),
    "flynn":    os.getenv("FLYNN_URL", "http://localhost:8090"),
    "story":    os.getenv("STORY_URL", "http://localhost:8001"),
}


def _get(url: str, timeout: float = 3.0) -> dict | None:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return json.loads(r.read())
    except Exception:
        return None


def digest_zelador() -> str:
    d = _get(f"{BASE_URLS['zelador']}/health")
    if not d:
        return "zelador: OFFLINE"
    up = d.get("servicos_up", 0)
    total = d.get("servicos_total", 0)
    status = "saudavel" if up == total else f"degradado ({up}/{total})"
    return f"infra: {status}"


def digest_flynn() -> str:
    d = _get(f"{BASE_URLS['flynn']}/health")
    if not d:
        return "flynn: OFFLINE"
    fases = d.get("fases_pendentes", "?")
    ciclo = d.get("ciclo_interval_seconds", 1800) // 60
    return f"flynn: ativo | {fases} fases pendentes | ciclo={ciclo}min"


def digest_agente(nome: str) -> str:
    d = _get(f"{BASE_URLS[nome]}/health")
    if not d:
        return f"{nome}: OFFLINE"
    status = d.get("status", d.get("agente", nome))
    return f"{nome}: {status}"


def gerar_digest(agentes: list[str], formato: str) -> str:
    """Gera digest compacto do estado do Nexus."""
    linhas = [f"[NEXUS DIGEST {datetime.now().strftime('%H:%M')}]"]
    for nome in agentes:
        if nome == "zelador":
            linhas.append(digest_zelador())
        elif nome == "flynn":
            linhas.append(digest_flynn())
        else:
            linhas.append(digest_agente(nome))

    if formato == "json":
        return json.dumps({"digest": linhas, "ts": datetime.now().isoformat()}, ensure_ascii=False, indent=2)
    return "\n".join(linhas)


def main():
    parser = argparse.ArgumentParser(description="Digest de agentes para LLMs")
    parser.add_argument("--agents", default="zelador,flynn", help="Agentes a incluir (csv)")
    parser.add_argument("--format", choices=["brief", "json"], default="brief")
    args = parser.parse_args()
    agentes = [a.strip() for a in args.agents.split(",") if a.strip()]
    print(gerar_digest(agentes, args.format))


if __name__ == "__main__":
    main()
