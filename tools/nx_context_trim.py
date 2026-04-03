#!/usr/bin/env python3
"""
nx_context_trim.py — Compressor de contexto para LLMs de baixa potência.
Uso: python nx_context_trim.py <texto_ou_arquivo> [--max-tokens 800] [--mode summary|bullet|truncate]

Reduz contexto preservando as partes mais relevantes.
Usado por Flynn, Zelador e Fundadores antes de chamar modelos menores (phi3, mistral).
"""
import argparse
import re
import sys
from pathlib import Path


def contar_tokens_aprox(texto: str) -> int:
    """Estimativa simples: ~4 chars por token."""
    return len(texto) // 4


def truncar_inteligente(texto: str, max_tokens: int) -> str:
    """Corta texto preservando início e fim (contexto mais relevante)."""
    max_chars = max_tokens * 4
    if len(texto) <= max_chars:
        return texto
    metade = max_chars // 2
    inicio = texto[:metade]
    fim = texto[-metade:]
    return f"{inicio}\n\n[... {contar_tokens_aprox(texto) - max_tokens} tokens omitidos ...]\n\n{fim}"


def extrair_bullets(texto: str, max_bullets: int = 8) -> str:
    """Extrai pontos-chave como bullets."""
    # Divide por sentenças ou linhas
    linhas = [l.strip() for l in re.split(r'[.\n]+', texto) if len(l.strip()) > 20]
    # Prioriza linhas com verbos de ação ou palavras-chave
    prioridade = ["deve", "precisa", "erro", "falha", "sucesso", "crítico",
                  "importante", "ação", "executar", "verificar", "corrigir",
                  "deploy", "build", "agente", "missão", "fase"]
    scored = []
    for l in linhas:
        score = sum(1 for p in prioridade if p.lower() in l.lower())
        scored.append((score, l))
    scored.sort(key=lambda x: -x[0])
    bullets = [f"• {l}" for _, l in scored[:max_bullets]]
    return "\n".join(bullets)


def resumir_para_llm(texto: str, max_tokens: int, modo: str) -> str:
    """Reduz contexto para caber em max_tokens."""
    tokens_atual = contar_tokens_aprox(texto)
    if tokens_atual <= max_tokens:
        return texto

    if modo == "truncate":
        return truncar_inteligente(texto, max_tokens)
    elif modo == "bullet":
        resultado = extrair_bullets(texto, max_bullets=max_tokens // 20)
        if contar_tokens_aprox(resultado) > max_tokens:
            return truncar_inteligente(resultado, max_tokens)
        return resultado
    else:  # summary
        # Remove repetições, linhas vazias duplas, timestamps redundantes
        texto = re.sub(r'\n{3,}', '\n\n', texto)
        texto = re.sub(r'\d{2}:\d{2}:\d{2}\s+\[[\w.]+\]\s+\w+:', '', texto)
        texto = re.sub(r'={10,}', '---', texto)
        return truncar_inteligente(texto, max_tokens)


def main():
    parser = argparse.ArgumentParser(description="Compressor de contexto para LLMs")
    parser.add_argument("entrada", help="Texto direto ou caminho para arquivo")
    parser.add_argument("--max-tokens", type=int, default=800, help="Máximo de tokens na saída")
    parser.add_argument("--mode", choices=["summary", "bullet", "truncate"], default="summary")
    parser.add_argument("--stats", action="store_true", help="Mostrar estatísticas")
    args = parser.parse_args()

    # Ler entrada
    p = Path(args.entrada)
    if p.exists():
        texto = p.read_text(encoding="utf-8")
    else:
        texto = args.entrada

    tokens_antes = contar_tokens_aprox(texto)
    resultado = resumir_para_llm(texto, args.max_tokens, args.mode)
    tokens_depois = contar_tokens_aprox(resultado)

    if args.stats:
        reducao = (1 - tokens_depois / tokens_antes) * 100 if tokens_antes > 0 else 0
        print(f"# Stats: {tokens_antes}→{tokens_depois} tokens ({reducao:.0f}% redução)", file=sys.stderr)

    print(resultado)


if __name__ == "__main__":
    main()
