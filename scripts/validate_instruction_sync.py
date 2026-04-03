"""Validate the Nexus workspace structure against the current function catalog.

This script checks whether the repository layout matches the expected agent
and infrastructure catalog described in the project instructions.

Usage:
    python scripts/validate_instruction_sync.py

Exit codes:
    0 - structure matches the catalog
    1 - one or more required items are missing or inconsistent
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable
import argparse
import json
import sys


ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class LayoutRule:
    """Expected layout for a Nexus component."""

    path: Path
    required_files: tuple[str, ...] = ()
    required_dirs: tuple[str, ...] = ()
    optional_files: tuple[str, ...] = ()
    notes: str = ""


@dataclass
class ValidationResult:
    """Collect validation findings for reporting."""

    checked: int = 0
    passed: int = 0
    failed: int = 0
    messages: list[str] = field(default_factory=list)

    def add_pass(self, message: str) -> None:
        self.checked += 1
        self.passed += 1
        self.messages.append(f"PASS: {message}")

    def add_fail(self, message: str) -> None:
        self.checked += 1
        self.failed += 1
        self.messages.append(f"FAIL: {message}")


AGENT_RULES: tuple[LayoutRule, ...] = (
    LayoutRule(
        path=Path("agents/cosmology/zelador"),
        required_files=("api.py", "Dockerfile", "requirements.txt"),
        optional_files=("cpf.py", "dna.yaml"),
        notes="Founder-lite agent: no CPF/DNA required today, but keep compatibility if added later.",
    ),
    LayoutRule(
        path=Path("agents/cosmology/arquiteto"),
        required_files=("api.py", "cpf.py", "dna.yaml", "Dockerfile", "requirements.txt"),
        required_dirs=("neuro",),
        notes="Full founder with LangGraph CPF and neuro modules.",
    ),
    LayoutRule(
        path=Path("agents/cosmology/oraculo"),
        required_files=("api.py", "cpf.py", "dna.yaml", "Dockerfile", "requirements.txt"),
        required_dirs=("neuro",),
        notes="Full founder with LangGraph CPF and neuro modules.",
    ),
    LayoutRule(
        path=Path("agents/cosmology/deus_ex_machina"),
        required_files=("api.py", "cpf.py", "dna.yaml", "Dockerfile", "requirements.txt"),
        required_dirs=("neuro",),
        notes="Full founder with LangGraph CPF and neuro modules.",
    ),
    LayoutRule(
        path=Path("agents/story"),
        required_files=("api.py", "cpf.py", "dna.yaml", "Dockerfile", "requirements.txt"),
        required_dirs=("neuro",),
        notes="Full persona agent.",
    ),
    LayoutRule(
        path=Path("agents/researcher"),
        required_files=("api.py", "cpf.py", "dna.yaml", "Dockerfile", "requirements.txt"),
        required_dirs=("neuro",),
        notes="Full persona agent.",
    ),
    LayoutRule(
        path=Path("agents/flynn"),
        required_files=("api.py", "cpf.py", "dna.yaml", "Dockerfile", "requirements.txt"),
        required_dirs=("neuro",),
        optional_files=("disc.yaml", "na_bus.py", "panel_app.py"),
        notes="Specialized agent with extra control files.",
    ),
    LayoutRule(
        path=Path("agents/system/contador"),
        required_files=("api.py", "config.yaml", "Dockerfile", "requirements.txt"),
        notes="System program: simple FastAPI service without CPF.",
    ),
    LayoutRule(
        path=Path("agents/system/cronista"),
        required_files=("api.py", "config.yaml", "Dockerfile", "requirements.txt"),
        notes="System program: simple FastAPI service without CPF.",
    ),
    LayoutRule(
        path=Path("agents/system/arbitro"),
        required_files=("api.py", "config.yaml", "Dockerfile", "requirements.txt"),
        notes="System program: simple FastAPI service without CPF.",
    ),
    LayoutRule(
        path=Path("agents/system/tradutor"),
        required_files=("api.py", "config.yaml", "Dockerfile", "requirements.txt"),
        notes="System program: simple FastAPI service without CPF.",
    ),
    LayoutRule(
        path=Path("agents/system/pesquisador"),
        required_files=("api.py", "config.yaml", "Dockerfile", "requirements.txt"),
        notes="System program: simple FastAPI service without CPF.",
    ),
)

REPO_RULES: tuple[LayoutRule, ...] = (
    LayoutRule(path=Path(".claude"), required_files=("CLAUDE.md",), notes="Project instruction source."),
    LayoutRule(path=Path(".github"), required_files=("copilot-instructions.md",), notes="VS Code / Copilot instructions."),
    LayoutRule(path=Path("docs"), required_files=("PROJECT-CONTEXT-SCAN.md", "ESTADO-TECNICO-ATUAL.md"), notes="Context and status documents."),
    LayoutRule(path=Path("infra"), required_files=("docker-compose.yml", "docker-compose-sistema.yml", "docker-compose-mundo.yml", "toolbox.md"), notes="Operational layer."),
    LayoutRule(path=Path("config"), required_files=("litellm_config.yaml",), notes="Model routing config."),
    LayoutRule(path=Path("shared"), required_dirs=("obsidian", "arquiteto"), notes="Shared libraries."),
    LayoutRule(path=Path("world"), required_files=("world_server.js", "agent_bot.js", "dashboard.js", "Dockerfile", "Dockerfile.dashboard"), notes="Visual world stack."),
)


def check_file(path: Path) -> bool:
    return path.is_file()


def check_dir(path: Path) -> bool:
    return path.is_dir()


def validate_rule(rule: LayoutRule, result: ValidationResult) -> None:
    base = ROOT / rule.path
    if not check_dir(base):
        result.add_fail(f"Missing directory: {rule.path.as_posix()}")
        return

    result.add_pass(f"Directory present: {rule.path.as_posix()}")

    for required_dir in rule.required_dirs:
        candidate = base / required_dir
        if check_dir(candidate):
            result.add_pass(f"Required directory present: {rule.path.as_posix()}/{required_dir}")
        else:
            result.add_fail(f"Missing required directory: {rule.path.as_posix()}/{required_dir}")

    for required_file in rule.required_files:
        candidate = base / required_file
        if check_file(candidate):
            result.add_pass(f"Required file present: {rule.path.as_posix()}/{required_file}")
        else:
            result.add_fail(f"Missing required file: {rule.path.as_posix()}/{required_file}")

    for optional_file in rule.optional_files:
        candidate = base / optional_file
        if check_file(candidate):
            result.add_pass(f"Optional file present: {rule.path.as_posix()}/{optional_file}")


def validate_instruction_sync() -> ValidationResult:
    """Validate repository structure against the current instruction catalog."""

    result = ValidationResult()

    for rule in REPO_RULES:
        validate_rule(rule, result)

    for rule in AGENT_RULES:
        validate_rule(rule, result)

    return result


def build_report(result: ValidationResult) -> str:
    """Build a human-readable report."""

    lines = [
        "Nexus instruction sync report",
        f"Root: {ROOT.as_posix()}",
        f"Checked: {result.checked} | Passed: {result.passed} | Failed: {result.failed}",
        "",
    ]
    lines.extend(result.messages)
    return "\n".join(lines)


def main(argv: Iterable[str] | None = None) -> int:
    """CLI entry point."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="Emit JSON instead of plain text.")
    args = parser.parse_args(list(argv) if argv is not None else None)

    result = validate_instruction_sync()

    if args.json:
        payload = {
            "root": ROOT.as_posix(),
            "checked": result.checked,
            "passed": result.passed,
            "failed": result.failed,
            "messages": result.messages,
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(build_report(result))

    return 0 if result.failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
