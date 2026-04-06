#!/usr/bin/env python3
"""
nx_agent_creation_checklist.py — Checklist executável para criação de novos agentes.

Objetivo:
- Validar se os agentes obrigatórios estão ativos para criar um novo agente.
- Validar disponibilidade dos endpoints críticos do fluxo.
- Opcionalmente executar validação de propósito no Oráculo.

Uso rápido:
    python tools/nx_agent_creation_checklist.py --modo criacao --tipo pessoa
    python tools/nx_agent_creation_checklist.py --modo criacao --tipo programa --format json
    python tools/nx_agent_creation_checklist.py --modo saude-sistema --format json
    python tools/nx_agent_creation_checklist.py --modo criacao --tipo pessoa --validate-purpose \
      --nome AgenteTeste --proposito "Analisar dados de saúde" --contexto "piloto"
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime
from typing import Any


BASE_URLS: dict[str, str] = {
    "flynn": os.getenv("FLYNN_URL", "http://localhost:8090"),
    "arquiteto": os.getenv("ARQUITETO_URL", "http://localhost:8100"),
    "oraculo": os.getenv("ORACULO_URL", "http://localhost:8101"),
    "zelador": os.getenv("ZELADOR_URL", "http://localhost:9002"),
    "dem": os.getenv("DEM_URL", "http://localhost:8114"),
}


REQUIRED_BY_TYPE: dict[str, list[str]] = {
    "pessoa": ["flynn", "arquiteto", "oraculo", "zelador"],
    "programa": ["flynn", "dem", "oraculo", "arquiteto", "zelador"],
}


CRITICAL_ENDPOINTS_BY_TYPE: dict[str, list[tuple[str, str]]] = {
    "pessoa": [
        ("arquiteto", "/criar-agente"),
        ("oraculo", "/validar-proposito"),
        ("zelador", "/implantar-agente"),
    ],
    "programa": [
        ("dem", "/propor-programa"),
        ("oraculo", "/validar-proposito"),
        ("arquiteto", "/criar-agente"),
        ("zelador", "/implantar-agente"),
    ],
}


SYSTEM_HEALTH_AGENTS: list[str] = ["flynn", "arquiteto", "dem", "oraculo", "zelador"]


SYSTEM_HEALTH_ENDPOINTS: list[tuple[str, str]] = [
    ("flynn", "/health"),
    ("arquiteto", "/health"),
    ("dem", "/health"),
    ("oraculo", "/health"),
    ("zelador", "/agentes"),
]


@dataclass
class CheckResult:
    check: str
    ok: bool
    details: str


def _request_json(url: str, method: str = "GET", body: dict[str, Any] | None = None, timeout: float = 5.0) -> tuple[int, dict[str, Any] | None, str]:
    data = None
    headers = {"Content-Type": "application/json"}
    if body is not None:
        data = json.dumps(body).encode("utf-8")

    req = urllib.request.Request(url=url, method=method, data=data, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            raw = response.read().decode("utf-8", errors="replace")
            try:
                parsed = json.loads(raw) if raw else {}
            except Exception:
                parsed = None
            return response.status, parsed, raw
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace") if exc.fp else ""
        try:
            parsed = json.loads(raw) if raw else None
        except Exception:
            parsed = None
        return exc.code, parsed, raw
    except Exception as exc:
        return 0, None, str(exc)


def check_health(agent: str, timeout: float) -> CheckResult:
    base = BASE_URLS[agent].rstrip("/")
    endpoint = "/health"
    effective_timeout = timeout
    if agent == "flynn":
        endpoint = "/health?neuron_timeout_seconds=0.2"
        effective_timeout = max(timeout, 12.0)
    status, payload, raw = _request_json(f"{base}{endpoint}", timeout=effective_timeout)
    ok = status == 200
    details = f"{agent} {endpoint} -> {status}"
    if payload and isinstance(payload, dict):
        service_status = payload.get("status")
        if service_status is not None:
            details += f" | status={service_status}"
    elif raw and not ok:
        details += f" | erro={raw[:180]}"
    return CheckResult(check=f"health:{agent}", ok=ok, details=details)


def check_endpoint_presence(agent: str, path: str, timeout: float) -> CheckResult:
    base = BASE_URLS[agent].rstrip("/")
    status, payload, raw = _request_json(f"{base}/openapi.json", method="GET", timeout=timeout)
    if status == 200 and isinstance(payload, dict):
        paths = payload.get("paths", {})
        if isinstance(paths, dict):
            normalized = path if path.startswith("/") else f"/{path}"
            exists = normalized in paths
            return CheckResult(
                check=f"endpoint:{agent}{path}",
                ok=exists,
                details=f"{agent} OPENAPI {normalized} -> {'encontrado' if exists else 'ausente'}",
            )

    details = f"{agent} OPENAPI /openapi.json -> {status}"
    if raw:
        details += f" | erro={raw[:180]}"
    return CheckResult(check=f"endpoint:{agent}{path}", ok=False, details=details)


def check_oraculo_purpose(nome: str, proposito: str, contexto: str, timeout: float) -> CheckResult:
    base = BASE_URLS["oraculo"].rstrip("/")
    status, payload, raw = _request_json(
        f"{base}/validar-proposito",
        method="POST",
        body={"nome": nome, "proposito": proposito, "contexto": contexto},
        timeout=timeout,
    )

    approved = False
    if isinstance(payload, dict):
        approved = bool(payload.get("aprovado", False))
    ok = status == 200 and approved

    details = f"oraculo /validar-proposito -> {status} | aprovado={approved}"
    if not ok:
        if isinstance(payload, dict) and payload.get("avaliacao"):
            details += f" | avaliacao={str(payload.get('avaliacao'))[:180]}"
        elif raw:
            details += f" | erro={raw[:180]}"
    return CheckResult(check="purpose:oraculo", ok=ok, details=details)


def run_checklist(tipo: str, timeout: float, validate_purpose: bool, nome: str, proposito: str, contexto: str) -> dict[str, Any]:
    checks: list[CheckResult] = []

    required_agents = REQUIRED_BY_TYPE[tipo]
    critical_endpoints = CRITICAL_ENDPOINTS_BY_TYPE[tipo]

    for agent in required_agents:
        checks.append(check_health(agent, timeout))

    for agent, path in critical_endpoints:
        checks.append(check_endpoint_presence(agent, path, timeout))

    if validate_purpose:
        checks.append(check_oraculo_purpose(nome=nome, proposito=proposito, contexto=contexto, timeout=timeout))

    ok_count = sum(1 for check in checks if check.ok)
    total = len(checks)
    ready = ok_count == total

    result = {
        "timestamp": datetime.now().isoformat(),
        "tipo": tipo,
        "required_agents": required_agents,
        "critical_endpoints": [f"{agent}{path}" for agent, path in critical_endpoints],
        "validate_purpose": validate_purpose,
        "ready_for_creation": ready,
        "summary": {
            "total_checks": total,
            "passed": ok_count,
            "failed": total - ok_count,
        },
        "checks": [
            {"check": check.check, "ok": check.ok, "details": check.details}
            for check in checks
        ],
        "next_action": (
            "Liberado para iniciar criação" if ready else "Bloquear criação e corrigir checks com falha"
        ),
    }
    return result


def run_system_health_check(timeout: float) -> dict[str, Any]:
    checks: list[CheckResult] = []

    for agent in SYSTEM_HEALTH_AGENTS:
        checks.append(check_health(agent, timeout))

    for agent, path in SYSTEM_HEALTH_ENDPOINTS:
        base = BASE_URLS[agent].rstrip("/")
        status, payload, raw = _request_json(f"{base}{path}", timeout=timeout)
        ok = status == 200
        details = f"{agent} GET {path} -> {status}"
        if isinstance(payload, dict) and "status" in payload:
            details += f" | status={payload.get('status')}"
        elif raw and not ok:
            details += f" | erro={raw[:180]}"
        checks.append(CheckResult(check=f"system:{agent}{path}", ok=ok, details=details))

    ok_count = sum(1 for check in checks if check.ok)
    total = len(checks)
    ready = ok_count == total

    return {
        "timestamp": datetime.now().isoformat(),
        "modo": "saude-sistema",
        "required_agents": SYSTEM_HEALTH_AGENTS,
        "required_endpoints": [f"{agent}{path}" for agent, path in SYSTEM_HEALTH_ENDPOINTS],
        "system_healthy": ready,
        "summary": {
            "total_checks": total,
            "passed": ok_count,
            "failed": total - ok_count,
        },
        "checks": [
            {"check": check.check, "ok": check.ok, "details": check.details}
            for check in checks
        ],
        "next_action": (
            "Sistema saudável para operação" if ready else "Corrigir serviços/endpoints com falha"
        ),
    }


def _print_text(result: dict[str, Any]) -> None:
    print(f"[CHECKLIST {result['timestamp']}]")
    if result.get("modo") == "saude-sistema":
        print(f"modo=saude-sistema | system_healthy={result['system_healthy']}")
    else:
        print(f"tipo={result['tipo']} | ready_for_creation={result['ready_for_creation']}")
    print(
        "checks: "
        f"{result['summary']['passed']}/{result['summary']['total_checks']} "
        "aprovados"
    )
    print("---")
    for check in result["checks"]:
        marker = "OK" if check["ok"] else "FAIL"
        print(f"[{marker}] {check['check']} :: {check['details']}")
    print("---")
    print(result["next_action"])


def main() -> int:
    parser = argparse.ArgumentParser(description="Checklist executável para criação de agentes")
    parser.add_argument("--modo", choices=["criacao", "saude-sistema"], default="criacao", help="Modo de execução")
    parser.add_argument("--tipo", choices=["pessoa", "programa"], help="Tipo de criação")
    parser.add_argument("--timeout", type=float, default=5.0, help="Timeout por chamada HTTP em segundos")
    parser.add_argument("--format", choices=["text", "json"], default="text", help="Formato de saída")
    parser.add_argument("--validate-purpose", action="store_true", help="Executa validação real no endpoint do Oráculo")
    parser.add_argument("--nome", default="AgentePreflight", help="Nome usado na validação de propósito")
    parser.add_argument("--proposito", default="Validar prontidão de criação de agente no Nexus", help="Propósito usado na validação de propósito")
    parser.add_argument("--contexto", default="preflight", help="Contexto usado na validação de propósito")
    args = parser.parse_args()

    if args.modo == "criacao":
        if not args.tipo:
            print("Erro: --tipo é obrigatório quando --modo criacao", file=sys.stderr)
            return 2
        result = run_checklist(
            tipo=args.tipo,
            timeout=args.timeout,
            validate_purpose=args.validate_purpose,
            nome=args.nome,
            proposito=args.proposito,
            contexto=args.contexto,
        )
    else:
        result = run_system_health_check(timeout=args.timeout)

    if args.format == "json":
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        _print_text(result)

    if args.modo == "saude-sistema":
        return 0 if result["system_healthy"] else 2
    return 0 if result["ready_for_creation"] else 2


if __name__ == "__main__":
    sys.exit(main())
