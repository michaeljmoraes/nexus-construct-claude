from __future__ import annotations

import json
import time
from pathlib import Path

import requests

BASE = "http://localhost:8090"
OUT = Path(__file__).with_name("flynn_two_missions_summary.txt")


def wait_idle(timeout_s: int = 180) -> None:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            health = requests.get(f"{BASE}/health", timeout=5).json()
            if not health.get("em_execucao"):
                return
        except Exception:
            time.sleep(2)
            continue
        time.sleep(2)
    raise RuntimeError("Flynn did not become idle in time")


def run_mission(descricao: str) -> dict:
    payload = {"descricao": descricao, "auto_executar": True}
    response = requests.post(f"{BASE}/missao", json=payload, timeout=180)
    response.raise_for_status()
    return response.json()


def summarize(result: dict) -> str:
    return "|".join(
        [
            result.get("missao_id", "-"),
            result.get("classificacao", {}).get("mission_class", "-"),
            str(result.get("classificacao", {}).get("llm_required", "-")),
            result.get("status", "-"),
            result.get("execucao", {}).get("status", "-"),
            result.get("execucao", {}).get("tipo", "-"),
        ]
    )


def main() -> None:
    wait_idle()
    det = run_mission("verificar saude dos servicos")
    wait_idle()
    cog = run_mission(
        "propor uma estrategia de evolucao do Flynn comparando caching local, Obsidian e Qdrant, com recomendacao final e justificativa de tradeoffs"
    )
    OUT.write_text(f"DET|{summarize(det)}\nCOG|{summarize(cog)}\n", encoding="utf-8")
    print("ok")


if __name__ == "__main__":
    main()
