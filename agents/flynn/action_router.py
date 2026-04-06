"""Planejamento de ações operacionais do Flynn.

O módulo classifica a intenção de uma missão em uma ação executável:
- delegar para outro agente
- criar script local do Flynn
- executar comando no host, quando houver comando explícito
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Literal


ActionType = Literal["delegar", "criar_script", "executar_host", "nenhuma"]


PROGRAM_INTENT_PHRASES: tuple[str, ...] = (
    "agente programa",
    "agente de programa",
    "programa agente",
    "programa de sistema",
    "novo programa",
    "programa novo",
    "criar programa",
    "faca um programa",
    "faça um programa",
    "governanca do programa",
    "governança do programa",
    "servico novo",
    "serviço novo",
)


AGENT_INTENT_PHRASES: tuple[str, ...] = (
    "novo agente",
    "criar agente",
    "agente novo",
    "agente de teste",
    "dna lab",
    "gerar dna",
    "criacao de agente",
    "criação de agente",
    "agente test",
)


@dataclass(frozen=True)
class ActionPlan:
    tipo: ActionType
    destino: str | None = None
    comando: list[str] | None = None
    script_nome: str | None = None
    script_conteudo: str | None = None
    motivo: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "tipo": self.tipo,
            "destino": self.destino,
            "comando": self.comando,
            "script_nome": self.script_nome,
            "script_conteudo": self.script_conteudo,
            "motivo": self.motivo,
        }


def _slug(texto: str) -> str:
    texto = texto.lower().strip()
    texto = re.sub(r"[^a-z0-9]+", "_", texto)
    return texto.strip("_")[:48] or "missao"


def _extrair_comando_host(texto: str) -> list[str] | None:
    padrao = re.search(r"(?im)^(?:HOSTCMD|HOST_CMD|COMANDO|CMD)\s*:\s*(.+)$", texto)
    if padrao:
        parte = padrao.group(1).strip()
        if parte:
            return [p for p in parte.split(" ") if p]
    return None


def _texto_indica_criacao_programa(texto: str) -> bool:
    texto_lower = texto.lower()
    if any(gatilho in texto_lower for gatilho in PROGRAM_INTENT_PHRASES):
        return True

    # Captura frases mistas, ex.: "crie um agente programa".
    return bool(re.search(r"\bprograma\b", texto_lower) and re.search(r"\b(criar|crie|novo|nova|gerar|faca|faça)\b", texto_lower))


def _texto_indica_criacao_agente(texto: str) -> bool:
    return any(gatilho in texto.lower() for gatilho in AGENT_INTENT_PHRASES)


def planear(
    missao: str,
    resposta: str = "",
    humana: bool = False,
    tipo_acao: str | None = None,
    destino: str | None = None,
    comando: str | list[str] | None = None,
    script_nome: str | None = None,
    script_conteudo: str | None = None,
) -> ActionPlan:
    """Classifica a missão em uma ação operacional provável.

    Intenções explícitas no payload sempre têm prioridade sobre heurísticas.
    """

    if tipo_acao:
        tipo = tipo_acao.strip().lower()
        if tipo == "delegar":
            destino_normalizado = (destino or "").strip().lower()
            if destino_normalizado not in {"arquiteto", "zelador", "oraculo", "dem"}:
                return ActionPlan(tipo="nenhuma", motivo="delegação explícita sem destino válido")
            return ActionPlan(tipo="delegar", destino=destino_normalizado, motivo="ação explícita no payload")

        if tipo == "criar_script":
            nome = script_nome or f"flynn_{_slug(missao)}.py"
            conteudo = script_conteudo or (
                "#!/usr/bin/env python3\n"
                "\"\"\"Script local criado pelo Flynn.\"\"\"\n\n"
                "def main() -> None:\n"
                f"    print({missao!r})\n\n"
                "if __name__ == '__main__':\n"
                "    main()\n"
            )
            return ActionPlan(tipo="criar_script", script_nome=nome, script_conteudo=conteudo, motivo="ação explícita no payload")

        if tipo == "executar_host":
            if comando is None:
                return ActionPlan(tipo="nenhuma", motivo="execução no host solicitada sem comando")
            if isinstance(comando, str):
                comando = [p for p in comando.split(" ") if p]
            return ActionPlan(tipo="executar_host", comando=list(comando), motivo="ação explícita no payload")

        if tipo == "nenhuma":
            return ActionPlan(tipo="nenhuma", motivo="sem ação explícita")

    texto = f"{missao}\n{resposta}".lower()
    comando = _extrair_comando_host(missao) or _extrair_comando_host(resposta)

    if _texto_indica_criacao_programa(texto):
        return ActionPlan(tipo="delegar", destino="dem", motivo="criação de programa ou governança de sistema")

    if _texto_indica_criacao_agente(texto):
        return ActionPlan(tipo="delegar", destino="arquiteto", motivo="criação de agente/código/DNA")

    if any(p in texto for p in ["infra", "container", "deploy", "build", "health", "reiniciar", "monitorar", "zelador"]):
        return ActionPlan(tipo="delegar", destino="zelador", motivo="operação de infraestrutura")

    if any(p in texto for p in ["propósito", "validar", "trajet", "consist", "oráculo", "prever"]):
        return ActionPlan(tipo="delegar", destino="oraculo", motivo="validação de propósito/trajectória")

    if any(p in texto for p in ["script", "automat", "rotina local", "task local", "automação local"]):
        nome = f"flynn_{_slug(missao)}.py"
        conteudo = (
            "#!/usr/bin/env python3\n"
            "\"\"\"Script local criado pelo Flynn.\"\"\"\n\n"
            "def main() -> None:\n"
            f"    print({missao!r})\n\n"
            "if __name__ == '__main__':\n"
            "    main()\n"
        )
        return ActionPlan(tipo="criar_script", script_nome=nome, script_conteudo=conteudo, motivo="automação local solicitada")

    if comando is not None:
        return ActionPlan(tipo="executar_host", comando=comando, motivo="comando explícito fornecido na missão")

    if humana:
        return ActionPlan(tipo="nenhuma", motivo="sem ação operacional necessária")

    return ActionPlan(tipo="nenhuma", motivo="sem intenção operacional detectada")
