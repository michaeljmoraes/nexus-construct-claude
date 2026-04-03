#!/usr/bin/env python3
"""
Switch de provider/modelo para Claude Code.
Modos: Anthropic Console, Blackbox.ai, OpenRouter, Ollama local.
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

# ── Paths ─────────────────────────────────────────────────────────────────────
LITELLM_CONFIG  = Path(r"C:\dev\ai-projects\nexus-construct\config\litellm_config.yaml")
CLAUDE_SETTINGS = Path.home() / ".claude" / "settings.json"

def _load_env_file(path: Path) -> None:
    """Carrega um arquivo .env simples sem sobrescrever variáveis já definidas."""
    if not path.exists():
        return

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


_load_env_file(Path(__file__).resolve().parents[1] / ".env")
_load_env_file(Path.cwd() / ".env")

LITELLM_MASTER_KEY = os.getenv("LITELLM_MASTER_KEY", "")
LITELLM_URL        = "http://localhost:4000"
ANTHROPIC_URL      = "https://api.anthropic.com"

BLOCK_START = "# MODO LOCAL"
BLOCK_END   = "# ANTHROPIC - Claude via API Nativa"

# ── Definicao dos modos ───────────────────────────────────────────────────────
#
# "settings"     : o que vai no env do settings.json
# "litellm_params": o bloco litellm_params que sera injetado nas entradas MODO LOCAL
#                   None = nao usa LiteLLM (ex: console direto)

MODES = [
    {
        "key":   "console",
        "label": "Anthropic Console   sua assinatura Pro/Max (sem API key)",
        "model": "claude-sonnet-4-6",
        "settings": {
            "ANTHROPIC_BASE_URL": ANTHROPIC_URL,
            "remove_keys": ["ANTHROPIC_API_KEY"],
        },
        "litellm_params": None,
    },
    {
        "key":   "blackbox",
        "label": "Blackbox.ai         Claude via proxy - barato / free tier",
        "model": "claude-sonnet-4-6",
        "settings": {
            "ANTHROPIC_BASE_URL": LITELLM_URL,
            "ANTHROPIC_API_KEY":  LITELLM_MASTER_KEY,
        },
        "litellm_params": (
            "      model: openai/anthropic/claude-sonnet-4-5\n"
            "      api_base: https://api.blackbox.ai/v1\n"
            "      api_key: os.environ/BLACKBOX_API_KEY"
        ),
    },
    {
        "key":   "openrouter",
        "label": "OpenRouter          Claude 3.5 Sonnet - pay per use",
        "model": "claude-sonnet-4-6",
        "settings": {
            "ANTHROPIC_BASE_URL": LITELLM_URL,
            "ANTHROPIC_API_KEY":  LITELLM_MASTER_KEY,
        },
        "litellm_params": (
            "      model: openrouter/anthropic/claude-sonnet-4.6\n"
            "      api_key: os.environ/OPENROUTER_API_KEY"
        ),
    },
    {
        "key":   "ollama_deepseek",
        "label": "Ollama deepseek-coder:6.7b   Codigo Python/YAML - melhor local",
        "model": "qwen-local",
        "settings": {
            "ANTHROPIC_BASE_URL": LITELLM_URL,
            "ANTHROPIC_API_KEY":  LITELLM_MASTER_KEY,
        },
        "litellm_params": (
            "      model: ollama/deepseek-coder:6.7b\n"
            "      api_base: http://host.docker.internal:11434"
        ),
        "ollama_model": "deepseek-coder:6.7b",
    },
    {
        "key":   "ollama_mistral",
        "label": "Ollama mistral:7b            Chat e instrucoes gerais",
        "model": "qwen-local",
        "settings": {
            "ANTHROPIC_BASE_URL": LITELLM_URL,
            "ANTHROPIC_API_KEY":  LITELLM_MASTER_KEY,
        },
        "litellm_params": (
            "      model: ollama/mistral:7b\n"
            "      api_base: http://host.docker.internal:11434"
        ),
        "ollama_model": "mistral:7b",
    },
    {
        "key":   "ollama_qwen",
        "label": "Ollama qwen2.5:7b            Bilingue PT/EN",
        "model": "qwen-local",
        "settings": {
            "ANTHROPIC_BASE_URL": LITELLM_URL,
            "ANTHROPIC_API_KEY":  LITELLM_MASTER_KEY,
        },
        "litellm_params": (
            "      model: ollama/qwen2.5:7b\n"
            "      api_base: http://host.docker.internal:11434"
        ),
        "ollama_model": "qwen2.5:7b",
    },
    {
        "key":   "ollama_phi3",
        "label": "Ollama phi3:mini             Leve e rapido",
        "model": "qwen-local",
        "settings": {
            "ANTHROPIC_BASE_URL": LITELLM_URL,
            "ANTHROPIC_API_KEY":  LITELLM_MASTER_KEY,
        },
        "litellm_params": (
            "      model: ollama/phi3:mini\n"
            "      api_base: http://host.docker.internal:11434"
        ),
        "ollama_model": "phi3:mini",
    },
]

# ── LiteLLM config ────────────────────────────────────────────────────────────
def litellm_get_current(text: str) -> str:
    """Detecta o modo atual lendo o primeiro litellm_params do bloco MODO LOCAL."""
    start = text.find(BLOCK_START)
    end   = text.find(BLOCK_END)
    if start == -1:
        return "?"
    block = text[start:end]

    if "blackbox.ai" in block:
        return "blackbox"
    if "openrouter.ai" in block:
        return "openrouter"
    m = re.search(r"model: ollama/(\S+)", block)
    if m:
        return f"ollama_{m.group(1).split(':')[0].replace('-','_')}"
    return "?"


def litellm_apply(text: str, params_block: str) -> str:
    """Substitui o bloco litellm_params de todas as entradas dentro do MODO LOCAL."""
    start = text.find(BLOCK_START)
    end   = text.find(BLOCK_END)
    if start == -1 or end == -1:
        print("ERRO: bloco MODO LOCAL nao encontrado.")
        sys.exit(1)

    # Substitui TODO o conteudo de litellm_params: ... ate a proxima entrada (- model_name: ou comentario)
    pattern = r"(    litellm_params:\n)(?:      .*\n)+"
    replacement = f"    litellm_params:\n{params_block}\n"
    new_block = re.sub(pattern, replacement, text[start:end])
    return text[:start] + new_block + text[end:]


# ── settings.json ─────────────────────────────────────────────────────────────
def settings_read() -> dict:
    return json.loads(CLAUDE_SETTINGS.read_text(encoding="utf-8"))


def settings_write(data: dict) -> None:
    CLAUDE_SETTINGS.write_text(
        json.dumps(data, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )


def settings_get_mode(data: dict) -> str:
    env     = data.get("env", {})
    base    = env.get("ANTHROPIC_BASE_URL", "")
    api_key = env.get("ANTHROPIC_API_KEY", "")
    if ANTHROPIC_URL in base and not api_key:
        return "console"
    if LITELLM_URL in base:
        return litellm_get_current(
            LITELLM_CONFIG.read_text(encoding="utf-8")
        )
    return "?"


def settings_apply(data: dict, mode: dict) -> dict:
    env = data.setdefault("env", {})
    cfg = mode["settings"]

    for k in cfg.get("remove_keys", []):
        env.pop(k, None)

    for k, v in cfg.items():
        if k != "remove_keys":
            env[k] = v

    if "model" in mode:
        data["model"] = mode["model"]

    return data


# ── Ollama ────────────────────────────────────────────────────────────────────
def ollama_pull_if_needed(model: str) -> None:
    result = subprocess.run(["ollama", "list"], capture_output=True, text=True)
    base = model.split(":")[0]
    if base not in result.stdout:
        print(f"  Baixando {model}...")
        subprocess.run(["ollama", "pull", model], check=True)


# ── Menu ──────────────────────────────────────────────────────────────────────
def main() -> None:
    settings = settings_read()
    current  = settings_get_mode(settings)

    current_label = next(
        (m["label"] for m in MODES if m["key"] == current),
        current
    )

    print()
    print("=" * 62)
    print("   Switch de Provider - Claude Code / Nexus")
    print("=" * 62)
    print(f"   Atual: {current_label}")
    print()
    print("   #   Provider")
    print("   " + "-" * 58)

    for i, mode in enumerate(MODES, 1):
        marker = "  [ATIVO]" if mode["key"] == current else ""
        print(f"   {i}.  {mode['label']}{marker}")

    print()
    print("   0.  Cancelar")
    print("=" * 62)

    try:
        choice = input("\n   Escolha: ").strip()
        if choice == "0":
            print("   Cancelado.")
            return
        mode = MODES[int(choice) - 1]
    except (ValueError, IndexError):
        print("   Opcao invalida.")
        sys.exit(1)

    if mode["key"] == current:
        print(f"\n   Ja esta usando este modo.")
        return

    print(f"\n   Trocando para: {mode['label']}")

    # Pull Ollama se necessario
    if ollama_model := mode.get("ollama_model"):
        ollama_pull_if_needed(ollama_model)

    # Atualiza litellm config (somente modos que usam LiteLLM)
    if mode["litellm_params"] is not None:
        litellm_text = LITELLM_CONFIG.read_text(encoding="utf-8")
        litellm_text = litellm_apply(litellm_text, mode["litellm_params"])
        LITELLM_CONFIG.write_text(litellm_text, encoding="utf-8")

        print("   Reiniciando nexus-litellm...", end=" ", flush=True)
        subprocess.run(["docker", "restart", "nexus-litellm"],
                       check=True, capture_output=True)
        print("OK")

    # Atualiza settings.json
    settings = settings_apply(settings, mode)
    settings_write(settings)

    print(f"\n   OK! Reinicie o Claude Code para aplicar.")

    if mode["key"] == "console":
        print()
        print("   Se necessario, rode no Claude Code:")
        print("     /logout   (e faca login quando solicitado)")

    print()


if __name__ == "__main__":
    main()
