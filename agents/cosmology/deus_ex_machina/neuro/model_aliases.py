"""Model alias helpers for local Ollama execution in DEM."""

from __future__ import annotations

import os


def use_ollama_direct() -> bool:
    return os.getenv("DEM_USE_OLLAMA_DIRECT", "true").strip().lower() in {"1", "true", "yes", "on"}


def resolve_model_name(model_name: str) -> str:
    """Resolve legacy *-local aliases to real Ollama model names when in direct mode."""
    if not use_ollama_direct():
        return model_name

    alias_map = {
        "mistral-local": "mistral:7b",
        "qwen-local": "qwen2.5:7b",
        "phi3-local": "phi3:mini",
        "deepseek-coder-local": "deepseek-coder:6.7b",
    }
    return alias_map.get(model_name, model_name)
