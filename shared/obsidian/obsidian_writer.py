"""
ObsidianWriter — Cérebro de longo prazo do Nexus Construct.
Persiste TUDO em Markdown: Registro Akáshico, Egregor, nascimentos,
erros férteis, sinapses, cronologia.

Vault padrão: infra/obsidian/
Configurável via env OBSIDIAN_VAULT_PATH.

Estrutura do vault:
  agentes/{nome}/akashico.md        — Registro Akáshico pesquisável
  agentes/{nome}/encarnacoes.md     — Timeline de encarnações
  agentes/{nome}/dna_snapshot.md    — Cópia legível do dna.yaml
  agentes/{nome}/sinapses.md        — Mapa de conexões
  egregor/index.md                  — Índice do Egregor
  egregor/contribuicoes/{nome}.md   — Contribuições ao Egregor
  egregor/erros_ferteis/{id}.md     — Erros Férteis
  cronologia/{ano}/{mes}/{dia}.md   — Log de eventos do dia
  00_DASHBOARD.md                   — Visão geral com Dataview queries
"""
import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


def _vault_path() -> Path:
    """Returns the Obsidian vault path (configurable via env)."""
    raw = os.getenv("OBSIDIAN_VAULT_PATH", "")
    if raw:
        return Path(raw)
    # Default: infra/obsidian/ relative to project root
    # Find project root by walking up from this file
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "infra").exists() or (parent / ".env").exists():
            return parent / "infra" / "obsidian"
    return Path("infra/obsidian")


class ObsidianWriter:
    """
    Central writer for the Obsidian vault.
    All agents use this to persist data in Markdown.
    """

    def __init__(self, vault_path: Optional[str] = None):
        self.vault = Path(vault_path) if vault_path else _vault_path()
        self.vault.mkdir(parents=True, exist_ok=True)
        self._ensure_structure()

    def _ensure_structure(self) -> None:
        """Creates the vault directory structure if not present."""
        dirs = [
            "agentes",
            "egregor/contribuicoes",
            "egregor/erros_ferteis",
            "cronologia",
            "biblioteca",
        ]
        for d in dirs:
            (self.vault / d).mkdir(parents=True, exist_ok=True)

        dashboard = self.vault / "00_DASHBOARD.md"
        if not dashboard.exists():
            dashboard.write_text(DASHBOARD_TEMPLATE, encoding="utf-8")

    # ── Core write/append/read ───────────────────────────────────────────────────

    async def write(self, path: str, content: str, frontmatter: Optional[dict] = None) -> None:
        """Writes (overwrites) a markdown file in the vault."""
        full_path = self.vault / path
        full_path.parent.mkdir(parents=True, exist_ok=True)
        if frontmatter:
            fm_lines = ["---"]
            for k, v in frontmatter.items():
                fm_lines.append(f"{k}: {v}")
            fm_lines.append("---\n")
            content = "\n".join(fm_lines) + content
        full_path.write_text(content, encoding="utf-8")
        logger.debug(f"[Obsidian] Escrito: {path}")

    async def append(self, path: str, content: str) -> None:
        """Appends content to an existing markdown file."""
        full_path = self.vault / path
        full_path.parent.mkdir(parents=True, exist_ok=True)
        with open(full_path, "a", encoding="utf-8") as f:
            f.write(f"\n{content}")

    async def read(self, path: str) -> str:
        """Reads a markdown file from the vault."""
        full_path = self.vault / path
        if not full_path.exists():
            return ""
        return full_path.read_text(encoding="utf-8")

    async def search(self, query: str, folder: str = "") -> list[str]:
        """Text search across vault markdown files."""
        base = self.vault / folder if folder else self.vault
        resultados = []
        for md_file in base.rglob("*.md"):
            try:
                if query.lower() in md_file.read_text(encoding="utf-8").lower():
                    resultados.append(str(md_file.relative_to(self.vault)))
            except Exception:
                pass
        return resultados

    # ── Agent-specific helpers ─────────────────────────────────────────────────────

    async def registrar_nascimento(self, nome: str, dna: dict) -> None:
        """Creates the agent's profile in the vault when born."""
        personalidade = dna.get("personalidade", {})
        inspiracoes = "\n".join(
            f"  - {i}" for i in personalidade.get("inspiracoes", [])
        ) or "  - N/A"

        # dna_snapshot.md
        await self.write(
            f"agentes/{nome}/dna_snapshot.md",
            DNA_SNAPSHOT_TEMPLATE.format(
                nome=nome,
                tipo=dna.get("tipo", "pessoa"),
                proposito=dna.get("proposito", ""),
                casa=dna.get("casa", ""),
                porta=dna.get("porta", ""),
                qi=dna.get("qi_nivel", ""),
                qe=dna.get("qe_nivel", ""),
                cpf_modelo=dna.get("cpf_modelo_inicial", ""),
                ciclos_totais=dna.get("ciclos_totais", "∞"),
                akashico=dna.get("akashico_collection", ""),
                arquetipo=personalidade.get("arquetipo", ""),
                inspiracoes=inspiracoes,
                tom=personalidade.get("tom", ""),
                data=datetime.now().strftime("%Y-%m-%d"),
            ),
            frontmatter={
                "agente": nome,
                "tipo": dna.get("tipo", "pessoa"),
                "legado_score": 0.0,
                "ciclos_restantes": dna.get("ciclos_restantes", "null"),
                "encarnacao": 1,
            },
        )

        # akashico.md — starts empty
        await self.write(
            f"agentes/{nome}/akashico.md",
            f"# Registro Akáshico — {nome}\n\nMemórias persistidas de cada missão.\n\n",
            frontmatter={"agente": nome, "tipo": "akashico"},
        )

        # encarnacoes.md
        await self.write(
            f"agentes/{nome}/encarnacoes.md",
            ENCARNACOES_TEMPLATE.format(nome=nome, data=datetime.now().strftime("%Y-%m-%d")),
            frontmatter={"agente": nome, "tipo": "encarnacoes", "encarnacao_atual": 1},
        )

        # sinapses.md
        await self.write(
            f"agentes/{nome}/sinapses.md",
            f"# Sinapses — {nome}\n\nConexões formadas com outros agentes.\n\n",
            frontmatter={"agente": nome, "tipo": "sinapses"},
        )

        # Log na cronologia do dia
        await self._log_cronologia(
            f"🟢 **{nome}** nasceu. Tipo: {dna.get('tipo')}. Propósito: {dna.get('proposito', '')[:80]}"
        )
        logger.info(f"[Obsidian] Agente {nome} registrado no vault.")

    async def registrar_missao(
        self,
        nome: str,
        missao: str,
        resposta: str,
        na_ativos: list,
        legado_delta: float,
        encarnacao: int = 1,
    ) -> None:
        """Appends a mission to the agent's Akáshico."""
        entrada = AKASHICO_ENTRADA_TEMPLATE.format(
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M"),
            missao=missao[:300],
            resposta=resposta[:500],
            na_ativos=", ".join(na_ativos),
            legado_delta=f"+{legado_delta:.3f}" if legado_delta >= 0 else f"{legado_delta:.3f}",
            encarnacao=encarnacao,
        )
        await self.append(f"agentes/{nome}/akashico.md", entrada)

    async def registrar_erro_fertil(
        self,
        nome: str,
        missao: str,
        erro: str,
        aprendizado: str,
    ) -> None:
        """Registers a Fertile Error in the Egregor."""
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        caminho = f"egregor/erros_ferteis/{nome}_{ts}.md"
        conteudo = ERRO_FERTIL_TEMPLATE.format(
            nome=nome,
            data=datetime.now().strftime("%Y-%m-%d %H:%M"),
            missao=missao[:300],
            erro=erro[:300],
            aprendizado=aprendizado[:400],
        )
        await self.write(
            caminho, conteudo,
            frontmatter={"agente": nome, "tipo": "erro_fertil", "data": datetime.now().strftime("%Y-%m-%d")},
        )
        await self._log_cronologia(f"🌱 **Erro Fértil** de {nome}: {aprendizado[:80]}")

    async def registrar_sinapse(self, agente_a: str, agente_b: str, descricao: str) -> None:
        """Records a synapse between two agents."""
        ts = datetime.now().strftime("%Y-%m-%d %H:%M")
        entrada = f"\n## {ts}\n**{agente_a}** ↔ **{agente_b}**\n{descricao}\n"
        await self.append(f"agentes/{agente_a}/sinapses.md", entrada)
        await self.append(f"agentes/{agente_b}/sinapses.md", entrada)
        await self._log_cronologia(f"🔗 Sinapse: **{agente_a}** ↔ **{agente_b}** — {descricao[:60]}")

    async def contribuir_egregor(self, nome: str, conteudo: str, tipo: str = "missao") -> None:
        """Adds a contribution to the shared Egregor."""
        ts = datetime.now().strftime("%Y-%m-%d %H:%M")
        entrada = f"\n### {ts} — {nome} ({tipo})\n{conteudo[:500]}\n"
        await self.append("egregor/index.md", entrada)

        agente_file = f"egregor/contribuicoes/{nome}.md"
        existing = await self.read(agente_file)
        if not existing:
            await self.write(agente_file, f"# Contribuições de {nome} ao Egregor\n\n")
        await self.append(agente_file, entrada)

    async def _log_cronologia(self, evento: str) -> None:
        """Logs an event to today's chronology file."""
        hoje = datetime.now()
        path = f"cronologia/{hoje.year}/{hoje.month:02d}/{hoje.strftime('%Y-%m-%d')}.md"
        ts = hoje.strftime("%H:%M")
        await self.append(path, f"\n- `{ts}` {evento}")


# ── Templates ────────────────────────────────────────────────────────────────────────────────

DASHBOARD_TEMPLATE = """\
# 🌐 Nexus Construct — Dashboard

> Atualizado automaticamente pelos agentes.

## Agentes Ativos

```dataview
TABLE agente, tipo, legado_score, ciclos_restantes, encarnacao
FROM "agentes"
WHERE file.name = "dna_snapshot"
SORT legado_score DESC
```

## Erros Férteis Recentes

```dataview
TABLE agente, data, file.name
FROM "egregor/erros_ferteis"
SORT data DESC
LIMIT 10
```

## Últimas Contribuições ao Egregor

```dataview
TABLE file.mtime, file.name
FROM "egregor/contribuicoes"
SORT file.mtime DESC
LIMIT 5
```
"""

DNA_SNAPSHOT_TEMPLATE = """\
# {nome}

## Identidade
- **Tipo:** {tipo}
- **Propósito:** {proposito}
- **Casa:** {casa}
- **Porta:** {porta}

## Capacidades
- **QI:** {qi} | **QE:** {qe}
- **CPF Model:** {cpf_modelo}
- **Ciclos Totais:** {ciclos_totais}
- **Akáshico:** `{akashico}`

## Personalidade
- **Arquétipo:** {arquetipo}
- **Inspirações:**
{inspiracoes}
- **Tom:** {tom}

## Registro
- **Nascimento:** {data}
- **Encarnação:** 1
- **Legado Score:** 0.0
"""

ENCARNACOES_TEMPLATE = """\
# Encarnações — {nome}

## Encarnação 1
- **Início:** {data}
- **Status:** ativa
- **Legado Score Final:** _em progresso_
- **Missões:** 0
"""

AKASHICO_ENTRADA_TEMPLATE = """\

---
### {timestamp} · Enc.{encarnacao}
**Missão:** {missao}

**Resposta:** {resposta}

**NAs ativos:** `{na_ativos}` · **Legado:** `{legado_delta}`
"""

ERRO_FERTIL_TEMPLATE = """\
# Erro Fértil — {nome}

**Data:** {data}

## A Missão
{missao}

## O Erro
{erro}

## O Aprendizado
{aprendizado}
"""
