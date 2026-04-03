"""
llm_helpers.py — Utilitários compartilhados para otimização de chamadas LLM.
Importável por qualquer agente do Nexus.

Uso:
    from shared.llm_helpers import build_compact_prompt, trim_to_tokens

Funções principais:
    build_compact_prompt(missao, contexto_dict, max_tokens) -> str
    trim_to_tokens(texto, max_tokens) -> str
    extract_action_items(texto) -> list[str]
"""
import re
from typing import Any


def trim_to_tokens(texto: str, max_tokens: int = 800) -> str:
    """Trunca texto para aproximadamente max_tokens, preservando início e fim."""
    max_chars = max_tokens * 4
    if len(texto) <= max_chars:
        return texto
    meio = max_chars // 2
    return texto[:meio] + f"\n[...omitido...]\n" + texto[-meio:]


def build_compact_prompt(
    missao: str,
    contexto: dict[str, Any],
    max_tokens: int = 600,
    idioma: str = "pt",
) -> str:
    """
    Constrói prompt comprimido para LLMs de baixa potência.

    Args:
        missao: Tarefa principal
        contexto: Dict com chaves opcionais: memoria, infra_status, fase_atual, na_outputs
        max_tokens: Limite de tokens do prompt resultante

    Returns:
        Prompt compacto em português (padrão) ou inglês
    """
    partes = []
    if idioma == "pt":
        partes.append(f"TAREFA: {missao[:200]}")
    else:
        partes.append(f"TASK: {missao[:200]}")

    # Infra status (sempre útil, curto)
    if contexto.get("infra_status"):
        partes.append(f"INFRA: {contexto['infra_status']}")

    # Fase atual
    if contexto.get("fase_atual"):
        partes.append(f"FASE: {contexto['fase_atual'][:100]}")

    # Memória (resumida)
    if contexto.get("memoria"):
        mem = contexto["memoria"]
        if isinstance(mem, list) and mem:
            partes.append(f"MEM: {str(mem[0])[:150]}")
        elif isinstance(mem, str):
            partes.append(f"MEM: {mem[:150]}")

    # Outputs dos NAs (apenas essencial)
    for na in ["na2_output", "na3_output", "na4_output", "na6_output"]:
        val = contexto.get(na, "")
        if val:
            label = na.replace("_output", "").upper()
            partes.append(f"{label}: {val[:100]}")

    prompt = "\n".join(partes)
    return trim_to_tokens(prompt, max_tokens)


def extract_action_items(texto: str) -> list[str]:
    """
    Extrai itens de ação de uma resposta de LLM.
    Reconhece padrões: numerados, bullet points, linhas com verbos de ação.
    """
    acoes = []
    verbos = r'\b(executar|verificar|corrigir|criar|atualizar|reiniciar|configurar|'
    verbos += r'deploy|build|implantar|iniciar|parar|monitorar|alertar|registrar|'
    verbos += r'delegar|solicitar|confirmar|validar)\b'

    for linha in texto.split('\n'):
        linha = linha.strip()
        if not linha or len(linha) < 10:
            continue
        # Numerado: "1. fazer algo"
        if re.match(r'^\d+[\.\)]\s+', linha):
            acoes.append(re.sub(r'^\d+[\.\)]\s+', '', linha))
        # Bullet: "- fazer algo" ou "• fazer algo"
        elif re.match(r'^[-•*]\s+', linha):
            acoes.append(re.sub(r'^[-•*]\s+', '', linha))
        # Verbo de ação em destaque
        elif re.search(verbos, linha, re.IGNORECASE) and len(linha) < 200:
            acoes.append(linha)

    return acoes[:10]  # máximo 10 ações


def format_na_outputs_compact(state: dict, max_chars_each: int = 120) -> str:
    """
    Formata outputs dos NAs de forma compacta para prompt do NA1.
    Reduz drasticamente o contexto sem perder o essencial.
    """
    partes = []
    mapa = {
        "na2_output": "TÉCNICO",
        "na3_output": "INTUITIVO",
        "na4_output": "EMOCIONAL",
        "na6_output": "EXECUTOR",
    }
    for key, label in mapa.items():
        val = state.get(key, "")
        if val:
            # Pega primeira sentença relevante
            primeira = val.split('.')[0].strip()[:max_chars_each]
            partes.append(f"{label}: {primeira}")
    return "\n".join(partes)
