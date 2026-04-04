"""Monitoramento leve de travamentos no fluxo Flynn -> Arquiteto -> Oráculo -> Zelador.

Uso:
    python scripts/temp_tools/monitor_creation_flow.py
    python scripts/temp_tools/monitor_creation_flow.py --lookback-minutes 60 --stall-minutes 10

Saída:
    - relatório textual do estado de cada etapa
    - exit code 0 quando o fluxo parece saudável
    - exit code 2 quando há sinal de travamento ou etapa ausente

O monitor usa docker logs quando o binário docker está disponível.
Quando roda dentro do Flynn, faz fallback para HTTP interno via /health,
/log e /atividade/estado.
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import logging
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from typing import Iterable
from urllib import error as urllib_error
from urllib import request as urllib_request


LOGGER = logging.getLogger("monitor_creation_flow")

DEFAULT_CONTAINERS = (
    "avatar-flynn",
    "founder-architect",
    "founder-oracle",
    "founder-caretaker",
)

SERVICE_URLS = {
    "avatar-flynn": "http://localhost:8090",
    "founder-architect": "http://founder-architect:8100",
    "founder-oracle": "http://founder-oracle:8101",
    "founder-caretaker": "http://founder-caretaker:9002",
}


@dataclasses.dataclass(slots=True)
class StageState:
    """Estado inferido de uma etapa do fluxo."""

    mission_received: bool = False
    architect_called: bool = False
    oracle_called: bool = False
    deploy_called: bool = False
    health_ok: bool = False
    last_signal: str = ""


def _docker_disponivel() -> bool:
    return shutil.which("docker") is not None


def _http_json(url: str, timeout_seconds: float = 5.0) -> tuple[int, dict | None, str]:
    request = urllib_request.Request(url, headers={"Accept": "application/json"})
    try:
        with urllib_request.urlopen(request, timeout=timeout_seconds) as response:
            body = response.read().decode("utf-8", errors="replace")
            payload = json.loads(body) if body else {}
            if not isinstance(payload, dict):
                payload = {"payload": payload}
            return int(getattr(response, "status", 200)), payload, body
    except urllib_error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace") if hasattr(exc, "read") else str(exc)
        try:
            payload = json.loads(body) if body else {}
        except Exception:
            payload = None
        return int(getattr(exc, "code", 0) or 0), payload if isinstance(payload, dict) else None, body
    except Exception as exc:
        return 0, None, str(exc)


def _idade_minutos_da_atividade(atividade_recente: list[dict]) -> float | None:
    if not atividade_recente:
        return None
    primeiro = atividade_recente[0]
    ts = primeiro.get("ts") if isinstance(primeiro, dict) else None
    if not isinstance(ts, str) or len(ts) < 8:
        return None
    try:
        hora, minuto, segundo = (int(parte) for parte in ts.split(":", 2))
        agora = datetime.now()
        ultimo = agora.replace(hour=hora, minute=minuto, second=segundo, microsecond=0)
        delta = agora - ultimo
        return max(delta.total_seconds() / 60.0, 0.0)
    except Exception:
        return None


def _avaliar_monitor_http(
    flynn_health: dict | None,
    flynn_estado: dict | None,
    flynn_log: dict | None,
    service_healths: dict[str, tuple[int, dict | None, str]],
    stall_minutes: int,
) -> tuple[dict[str, StageState], bool]:
    """Monta o relatório do monitor sem depender do binário docker."""

    states = {name: StageState() for name in DEFAULT_CONTAINERS}
    overall_ok = True

    atividade_recente: list[dict] = []
    missoes: list[dict] = []
    if isinstance(flynn_log, dict):
        if isinstance(flynn_log.get("atividade_recente"), list):
            atividade_recente = flynn_log.get("atividade_recente", [])
        if isinstance(flynn_log.get("missoes"), list):
            missoes = flynn_log.get("missoes", [])

    estado = flynn_estado if isinstance(flynn_estado, dict) else {}
    texto_recente = " ".join(
        str(item.get("msg", "")) for item in atividade_recente if isinstance(item, dict)
    ).lower()
    missao_atual = str(estado.get("missao_atual", "")).strip()
    em_execucao = bool(estado.get("em_execucao", False))
    idade_minutos = _idade_minutos_da_atividade(atividade_recente)

    flynn = states["avatar-flynn"]
    flynn.mission_received = bool(missao_atual or missoes)
    flynn.architect_called = any(chave in texto_recente for chave in ("arquiteto", "preflight", "criação via arquiteto", "criacao via arquiteto"))
    flynn.oracle_called = any(chave in texto_recente for chave in ("oráculo", "oracle", "validar-proposito", "validar propósito"))
    flynn.deploy_called = any(chave in texto_recente for chave in ("zelador", "implantar-agente", "implantar agente"))
    flynn.health_ok = bool(flynn_health and int(flynn_health.get("status_code", 0)) == 200)
    if em_execucao:
        if idade_minutos is not None:
            flynn.last_signal = f"execução ativa há {idade_minutos:.1f} min"
            if idade_minutos > stall_minutes:
                flynn.health_ok = False
                overall_ok = False
        else:
            flynn.last_signal = "execução ativa"
    elif missao_atual:
        flynn.last_signal = f"missão atual: {missao_atual}"
    else:
        flynn.last_signal = "sem missão ativa"

    if not flynn.health_ok:
        overall_ok = False

    for container in ("founder-architect", "founder-oracle", "founder-caretaker"):
        state = states[container]
        status_code, payload, raw = service_healths.get(container, (0, None, ""))
        state.health_ok = status_code == 200
        if payload and isinstance(payload, dict):
            state.last_signal = str(payload.get("status") or payload.get("agente") or f"health {status_code}")
        elif raw:
            state.last_signal = raw[:120]
        else:
            state.last_signal = f"health {status_code}" if status_code else "sem resposta"
        if not state.health_ok:
            overall_ok = False

    return states, overall_ok


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Monitora travamentos no fluxo de criação de agentes do Nexus.",
    )
    parser.add_argument(
        "--lookback-minutes",
        type=int,
        default=30,
        help="Janela de logs analisada em minutos.",
    )
    parser.add_argument(
        "--stall-minutes",
        type=int,
        default=10,
        help="Tempo sem progresso para considerar travamento.",
    )
    parser.add_argument(
        "--containers",
        nargs="+",
        default=list(DEFAULT_CONTAINERS),
        help="Lista de containers monitorados.",
    )
    parser.add_argument(
        "--follow",
        action="store_true",
        help="Mantém monitoramento contínuo em loop.",
    )
    parser.add_argument(
        "--interval-seconds",
        type=int,
        default=30,
        help="Intervalo entre varreduras quando --follow está ativo.",
    )
    return parser.parse_args()


def _run_docker_logs(container: str, lookback_minutes: int) -> str:
    since = f"{lookback_minutes}m"
    cmd = ["docker", "logs", f"--since={since}", container]
    result = subprocess.run(cmd, check=False, capture_output=True, text=True)
    output = (result.stdout or "") + ("\n" + result.stderr if result.stderr else "")
    return output.strip()


def _analyze_flynn(logs: str) -> StageState:
    state = StageState()
    text = logs.lower()

    if "nova missão recebida" in text or "criar um agente de teste" in text:
        state.mission_received = True
        state.last_signal = "missão recebida"

    if "solicitação ao arquiteto" in text or "solicitar ao arquiteto" in text:
        state.architect_called = True
        state.last_signal = "Arquiteto acionado"

    if "/validar-proposito" in text or "validar propósito" in text or "validar-proposito" in text:
        state.oracle_called = True
        state.last_signal = "Oráculo acionado"

    if "/implantar-agente" in text or "implantar agente" in text:
        state.deploy_called = True
        state.last_signal = "Zelador acionado"

    if "missão" in text and "concluída" in text:
        state.health_ok = True

    return state


def _analyze_architect(logs: str) -> StageState:
    state = StageState()
    text = logs.lower()

    if "validar-proposito" in text or "validação de propósito" in text:
        state.oracle_called = True
        state.last_signal = "Consulta ao Oráculo"

    if "bloqueado_por_oraculo" in text or "validação de propósito reprovada" in text:
        state.last_signal = "Bloqueado pelo Oráculo"

    if "criado" in text or "arquivos_criados" in text:
        state.architect_called = True
        state.last_signal = "Criação iniciada/concluída"

    return state


def _analyze_oracle(logs: str) -> StageState:
    state = StageState()
    text = logs.lower()

    if "/validar-proposito" in text:
        state.oracle_called = True
        state.last_signal = "Validação executada"

    if "/certificar-onboarding" in text:
        state.health_ok = True
        state.last_signal = "Certificação de onboarding exposta"

    return state


def _analyze_caretaker(logs: str) -> StageState:
    state = StageState()
    text = logs.lower()

    if "/implantar-agente" in text or "implantar-agente" in text:
        state.deploy_called = True
        state.last_signal = "Implantação recebida"

    if "health" in text and "200" in text:
        state.health_ok = True
        state.last_signal = "Health OK"

    return state


def _merge_states(states: Iterable[StageState]) -> StageState:
    merged = StageState()
    for state in states:
        merged.mission_received |= state.mission_received
        merged.architect_called |= state.architect_called
        merged.oracle_called |= state.oracle_called
        merged.deploy_called |= state.deploy_called
        merged.health_ok |= state.health_ok
        if state.last_signal:
            merged.last_signal = state.last_signal
    return merged


def _print_report(container_states: dict[str, StageState], lookback_minutes: int) -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    print(f"Nexus Creation Flow Monitor — {now}")
    print(f"Janela de análise: últimos {lookback_minutes} minutos\n")

    overall_ok = True
    for name, state in container_states.items():
        print(f"[{name}]")
        print(f"  missão recebida: {state.mission_received}")
        print(f"  arquiteto acionado: {state.architect_called}")
        print(f"  oráculo acionado: {state.oracle_called}")
        print(f"  zelador acionado: {state.deploy_called}")
        print(f"  health/graduação ok: {state.health_ok}")
        print(f"  último sinal: {state.last_signal or 'n/a'}")

        if name == "avatar-flynn" and state.mission_received and not state.architect_called:
            print("  ALERTA: Flynn recebeu missão, mas não delegou ao Arquiteto.")
            overall_ok = False
        if name == "founder-architect" and state.architect_called and not state.oracle_called:
            print("  ALERTA: Arquiteto iniciou fluxo, mas Oráculo não foi acionado.")
            overall_ok = False
        if name == "founder-oracle" and state.oracle_called and not state.deploy_called:
            print("  ALERTA: Oráculo respondeu, mas não há sinal de implantação.")
            overall_ok = False
        print()

    return 0 if overall_ok else 2


def _print_http_report(container_states: dict[str, StageState], lookback_minutes: int, stall_minutes: int) -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    print(f"Nexus Creation Flow Monitor — {now}")
    print("Modo de monitoramento: HTTP interno (fallback sem docker)")
    print(f"Janela de análise: últimos {lookback_minutes} minutos | limite de travamento: {stall_minutes} minutos\n")

    overall_ok = True
    for name, state in container_states.items():
        print(f"[{name}]")
        print(f"  missão recebida: {state.mission_received}")
        print(f"  arquiteto acionado: {state.architect_called}")
        print(f"  oráculo acionado: {state.oracle_called}")
        print(f"  zelador acionado: {state.deploy_called}")
        print(f"  health/graduação ok: {state.health_ok}")
        print(f"  último sinal: {state.last_signal or 'n/a'}")

        if name == "avatar-flynn" and not state.health_ok:
            print("  ALERTA: Flynn está em execução prolongada ou sem saúde confirmada.")
            overall_ok = False
        if name in {"founder-architect", "founder-oracle", "founder-caretaker"} and not state.health_ok:
            print(f"  ALERTA: {name} não respondeu ao health.")
            overall_ok = False
        print()

    return 0 if overall_ok else 2


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(name)s] %(levelname)s: %(message)s")
    args = _parse_args()

    if not _docker_disponivel():
        flynn_health_code, flynn_health_payload, _ = _http_json(f"{SERVICE_URLS['avatar-flynn']}/health")
        _, flynn_estado_payload, _ = _http_json(f"{SERVICE_URLS['avatar-flynn']}/atividade/estado")
        _, flynn_log_payload, _ = _http_json(f"{SERVICE_URLS['avatar-flynn']}/log")
        service_healths = {
            container: _http_json(f"{SERVICE_URLS[container]}/health")
            for container in ("founder-architect", "founder-oracle", "founder-caretaker")
        }
        container_states, _ = _avaliar_monitor_http(
            {"status_code": flynn_health_code, **(flynn_health_payload or {})},
            flynn_estado_payload,
            flynn_log_payload,
            service_healths,
            args.stall_minutes,
        )
        return _print_http_report(container_states, args.lookback_minutes, args.stall_minutes)

    while True:
        try:
            logs = {container: _run_docker_logs(container, args.lookback_minutes) for container in args.containers}
        except FileNotFoundError:
            print("Docker não encontrado no PATH.", file=sys.stderr)
            return 2
        except Exception as exc:  # pragma: no cover - safety net
            print(f"Falha ao coletar logs: {exc}", file=sys.stderr)
            return 2

        container_states = {
            "avatar-flynn": _analyze_flynn(logs.get("avatar-flynn", "")),
            "founder-architect": _analyze_architect(logs.get("founder-architect", "")),
            "founder-oracle": _analyze_oracle(logs.get("founder-oracle", "")),
            "founder-caretaker": _analyze_caretaker(logs.get("founder-caretaker", "")),
        }
        exit_code = _print_report(container_states, args.lookback_minutes)
        if not args.follow:
            return exit_code

        if exit_code != 0:
            LOGGER.warning("Fluxo com travamento detectado; mantendo monitoramento contínuo.")
        else:
            LOGGER.info("Fluxo saudável neste ciclo.")

        try:
            import time

            time.sleep(max(args.interval_seconds, 5))
        except KeyboardInterrupt:
            return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
