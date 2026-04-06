"""Smoke test runtime for Nexus core agents.

Checks health, async mission dispatch, task listing and mission status endpoints
for Flynn, Arquiteto, Oraculo, DEM and Zelador.
"""

from __future__ import annotations

import argparse
import json
import socket
import sys
import time
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


@dataclass
class ServiceConfig:
    name: str
    base_url: str
    status_path_template: str | None


@dataclass
class ServiceResult:
    name: str
    health_ok: bool
    post_ok: bool
    mission_id: str | None
    mission_status: str | None
    tarefas_ok: bool
    ultima_exec_ok: bool
    error: str | None = None


SERVICES: list[ServiceConfig] = [
    ServiceConfig("flynn", "http://localhost:8090", None),
    ServiceConfig("arquiteto", "http://localhost:8100", "/missoes/{mission_id}"),
    ServiceConfig("oraculo", "http://localhost:8101", "/missao/{mission_id}"),
    ServiceConfig("dem", "http://localhost:8114", "/missao/{mission_id}"),
    ServiceConfig("zelador", "http://localhost:9002", "/missao/{mission_id}"),
]


def _http_json(method: str, url: str, payload: dict[str, Any] | None, timeout: float) -> tuple[int, Any]:
    data: bytes | None = None
    headers = {"Accept": "application/json"}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"

    req = Request(url=url, data=data, headers=headers, method=method)
    try:
        with urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8")
            try:
                parsed = json.loads(body) if body else {}
            except json.JSONDecodeError:
                parsed = {"raw": body}
            return resp.status, parsed
    except HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(body) if body else {}
        except json.JSONDecodeError:
            parsed = {"raw": body}
        return exc.code, parsed
    except (TimeoutError, socket.timeout) as exc:
        return 0, {"error": f"timeout: {exc}"}
    except URLError as exc:
        return 0, {"error": str(exc)}
    except Exception as exc:
        return 0, {"error": str(exc)}


def _mission_payload(service_name: str) -> dict[str, Any]:
    return {
        "descricao": f"Smoke runtime {service_name}",
        "executar_async": True,
        "requested_by": "delphus",
        "owned_by": service_name,
    }


def run_smoke(timeout: float, wait_seconds: float) -> dict[str, Any]:
    started_at = datetime.now().isoformat()
    results: list[ServiceResult] = []

    for svc in SERVICES:
        health_ok = False
        post_ok = False
        mission_id: str | None = None
        mission_status: str | None = None
        tarefas_ok = False
        ultima_exec_ok = False
        error: str | None = None

        health_code, _ = _http_json("GET", f"{svc.base_url}/health", None, timeout)
        health_ok = health_code == 200

        if health_ok:
            post_code, post_payload = _http_json(
                "POST",
                f"{svc.base_url}/missao",
                _mission_payload(svc.name),
                timeout,
            )
            post_ok = post_code in (200, 202)
            mission_id = post_payload.get("missao_id") if isinstance(post_payload, dict) else None
            if not post_ok:
                error = f"POST /missao failed with status={post_code}"

            tarefas_code, _ = _http_json("GET", f"{svc.base_url}/tarefas?limit=1", None, timeout)
            tarefas_ok = tarefas_code == 200

            ultima_code, _ = _http_json("GET", f"{svc.base_url}/ultima-execucao", None, timeout)
            ultima_exec_ok = ultima_code in (200, 404)

            if mission_id and svc.status_path_template:
                time.sleep(wait_seconds)
                status_path = svc.status_path_template.format(mission_id=mission_id)
                status_code, status_payload = _http_json("GET", f"{svc.base_url}{status_path}", None, timeout)
                if status_code == 200 and isinstance(status_payload, dict):
                    mission_status = str(status_payload.get("status"))
                else:
                    mission_status = f"status_http_{status_code}"

        else:
            error = "GET /health failed"

        results.append(
            ServiceResult(
                name=svc.name,
                health_ok=health_ok,
                post_ok=post_ok,
                mission_id=mission_id,
                mission_status=mission_status,
                tarefas_ok=tarefas_ok,
                ultima_exec_ok=ultima_exec_ok,
                error=error,
            )
        )

    all_ok = all(r.health_ok and r.post_ok and r.tarefas_ok for r in results)
    ended_at = datetime.now().isoformat()
    return {
        "started_at": started_at,
        "ended_at": ended_at,
        "all_ok": all_ok,
        "services": [asdict(r) for r in results],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run runtime smoke checks across Nexus core agents.")
    parser.add_argument("--timeout", type=float, default=20.0, help="HTTP timeout in seconds")
    parser.add_argument("--wait-seconds", type=float, default=2.0, help="Wait before polling mission status")
    args = parser.parse_args()

    report = run_smoke(timeout=args.timeout, wait_seconds=args.wait_seconds)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report.get("all_ok") else 2


if __name__ == "__main__":
    raise SystemExit(main())
