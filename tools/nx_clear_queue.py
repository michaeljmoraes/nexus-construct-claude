"""Utility to clear mission queues across Nexus agents via HTTP admin endpoints."""

from __future__ import annotations

import argparse
import json
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass


DEFAULT_AGENT_URLS = [
    "http://localhost:8090",  # flynn
    "http://localhost:8100",  # arquiteto
    "http://localhost:8101",  # oraculo
    "http://localhost:8114",  # deus_ex_machina
    "http://localhost:9002",  # zelador
    "http://localhost:8001",  # story
    "http://localhost:8002",  # researcher
    "http://localhost:9001",  # contador
    "http://localhost:9003",  # cronista
    "http://localhost:9004",  # arbitro
    "http://localhost:9005",  # tradutor
    "http://localhost:9006",  # pesquisador
]


@dataclass
class EndpointTry:
    path: str
    method: str = "POST"


def _post_json(url: str) -> tuple[int, str]:
    req = urllib.request.Request(url, method="POST", data=b"{}")
    req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=10) as resp:
        body = resp.read().decode("utf-8", errors="replace")
        return resp.status, body


def _try_clear(base_url: str, include_history: bool) -> dict[str, object]:
    base = base_url.rstrip("/")
    endpoints = [
        EndpointTry(path="/fila/limpar?somente_criacao=true"),
        EndpointTry(path="/fila/limpar?somente_criacao=false"),
        EndpointTry(path="/queue/clear"),
    ]
    if include_history:
        endpoints.append(EndpointTry(path="/missoes/limpar"))

    attempts: list[dict[str, object]] = []
    for ep in endpoints:
        target = f"{base}{ep.path}"
        try:
            status, body = _post_json(target)
            return {
                "agent": base,
                "ok": True,
                "endpoint": ep.path,
                "status": status,
                "response": body,
                "attempts": attempts,
            }
        except urllib.error.HTTPError as exc:
            attempts.append({"endpoint": ep.path, "status": exc.code, "error": str(exc)})
        except Exception as exc:  # pragma: no cover - defensive
            attempts.append({"endpoint": ep.path, "status": None, "error": str(exc)})

    return {
        "agent": base,
        "ok": False,
        "endpoint": None,
        "status": None,
        "response": "",
        "attempts": attempts,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Clear mission queues from Nexus agents.")
    parser.add_argument("--url", action="append", dest="urls", help="Agent base URL, repeatable.")
    parser.add_argument(
        "--all-core",
        action="store_true",
        help="Target all core/founder/system agents on localhost.",
    )
    parser.add_argument(
        "--include-history",
        action="store_true",
        help="Also call /missoes/limpar when available.",
    )
    args = parser.parse_args()

    targets = list(args.urls or [])
    if args.all_core or not targets:
        targets.extend(DEFAULT_AGENT_URLS)

    # Preserve order while removing duplicates
    seen: set[str] = set()
    deduped: list[str] = []
    for target in targets:
        normalized = target.rstrip("/")
        if normalized in seen:
            continue
        seen.add(normalized)
        deduped.append(normalized)

    results = [_try_clear(url, include_history=args.include_history) for url in deduped]
    print(json.dumps({"results": results}, ensure_ascii=False, indent=2))

    return 0 if any(result["ok"] for result in results) else 2


if __name__ == "__main__":
    raise SystemExit(main())
