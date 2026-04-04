"""Benchmark fechado de modelos locais para a classificação do CPF.

Executa o mesmo prompt em múltiplos modelos locais do Ollama e imprime
tempo de resposta e conteúdo retornado sem qualquer interação humana.
"""
from __future__ import annotations

import argparse
import json
import time
import urllib.request


DEFAULT_MODELS = ["qwen2.5:7b", "deepseek-coder:6.7b", "mistral:7b", "phi3:mini"]
DEFAULT_PROMPT = (
    "Voce e o CPF. Classifique a missao: Verifique se o container esta online e registre o estado. "
    "Responda apenas com uma palavra: deterministica, cognitiva ou ambigua."
)
OLLAMA_URL = "http://localhost:11434/api/generate"


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(description="Benchmark fechado de modelos locais para o CPF.")
    parser.add_argument("--prompt", default=DEFAULT_PROMPT, help="Prompt fechado do CPF.")
    parser.add_argument(
        "--models",
        nargs="+",
        default=DEFAULT_MODELS,
        help="Lista de modelos Ollama a testar.",
    )
    parser.add_argument("--timeout", type=int, default=180, help="Timeout por chamada, em segundos.")
    return parser.parse_args()


def call_model(model: str, prompt: str, timeout_seconds: int) -> tuple[float, str]:
    """Call a single model and return elapsed milliseconds plus trimmed response."""
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": 0},
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        OLLAMA_URL,
        data=data,
        headers={"Content-Type": "application/json"},
    )
    start = time.perf_counter()
    with urllib.request.urlopen(req, timeout=timeout_seconds) as resp:
        body = resp.read().decode("utf-8")
    elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
    response = json.loads(body)
    text = (response.get("response") or "").strip().replace("\n", " ")
    return elapsed_ms, text


def main() -> int:
    """Run the benchmark and print a compact report."""
    args = parse_args()
    for model in args.models:
        elapsed_ms, text = call_model(model, args.prompt, args.timeout)
        print(f"{model}\t{elapsed_ms} ms\t{text}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())