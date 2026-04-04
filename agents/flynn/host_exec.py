"""Execução de comandos do Flynn no host onde ele estiver hospedado.

O objetivo é permitir automação operacional controlada.
Por padrão a execução fica desativada por variável de ambiente.
"""
from __future__ import annotations

import os
import shlex
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any


_DEFAULT_ALLOWLIST = "python,python3,pip,pip3,git,gh,docker,docker-compose,docker.exe,powershell,pwsh,curl,whoami,ipconfig,ping"
_DEFAULT_BLOCK_PATTERNS = "rm -rf,del /f /s /q,format,cipher /w,shutdown,reboot,poweroff,mkfs,dd if=,> /dev/, :(){:|:&};:,curl | bash,wget | sh"


def _flag_ativa(nome: str, padrao: str = "false") -> bool:
    return os.getenv(nome, padrao).strip().lower() == "true"


@dataclass(frozen=True)
class HostExecResult:
    comando: list[str]
    exit_code: int
    stdout: str
    stderr: str
    duration_seconds: float

    def as_dict(self) -> dict[str, Any]:
        return {
            "comando": self.comando,
            "exit_code": self.exit_code,
            "stdout": self.stdout,
            "stderr": self.stderr,
            "duration_seconds": round(self.duration_seconds, 3),
        }


def exec_enabled() -> bool:
    """Indica se a execução de comandos está habilitada."""
    return _flag_ativa("FLYNN_HOST_EXEC_ENABLED", "false")


def _normalizar_comando(comando: str | list[str]) -> list[str]:
    if isinstance(comando, list):
        if not comando:
            raise ValueError("Comando vazio.")
        return [str(item) for item in comando]

    texto = comando.strip()
    if not texto:
        raise ValueError("Comando vazio.")
    return shlex.split(texto, posix=os.name != "nt")


def _parse_csv_env(nome: str, padrao: str) -> list[str]:
    bruto = os.getenv(nome, padrao)
    return [item.strip().lower() for item in bruto.split(",") if item.strip()]


def _validar_comando(args: list[str]) -> None:
    if not args:
        raise ValueError("Comando vazio.")

    allowlist = _parse_csv_env("FLYNN_HOST_EXEC_ALLOWLIST", _DEFAULT_ALLOWLIST)
    command = Path(args[0]).name.lower()

    if allowlist and "*" not in allowlist and command not in allowlist:
        raise ValueError(f"Comando não permitido pela allowlist: {command}")

    joined = " ".join(args).lower()
    blocked_patterns = _parse_csv_env("FLYNN_HOST_EXEC_BLOCK_PATTERNS", _DEFAULT_BLOCK_PATTERNS)
    for pattern in blocked_patterns:
        if pattern and pattern in joined:
            raise ValueError(f"Comando bloqueado por política de segurança: {pattern}")


def executar_comando(
    comando: str | list[str],
    cwd: str | Path | None = None,
    timeout_seconds: int = 30,
) -> HostExecResult:
    """Executa um comando localmente sem shell e captura saída completa."""

    if not exec_enabled():
        raise PermissionError("Execução de comandos desabilitada por configuração.")

    args = _normalizar_comando(comando)
    _validar_comando(args)
    inicio = time.monotonic()
    processo = subprocess.run(
        args,
        cwd=str(cwd) if cwd is not None else None,
        capture_output=True,
        text=True,
        timeout=timeout_seconds,
        shell=False,
        check=False,
    )
    duracao = time.monotonic() - inicio
    return HostExecResult(
        comando=args,
        exit_code=processo.returncode,
        stdout=processo.stdout or "",
        stderr=processo.stderr or "",
        duration_seconds=duracao,
    )
