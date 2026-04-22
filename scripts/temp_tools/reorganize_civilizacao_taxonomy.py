from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
import re
import shutil


@dataclass(frozen=True)
class MoveSpec:
    source: str
    target: str


MOVE_SPECS: tuple[MoveSpec, ...] = (
    MoveSpec("00_CIVILIZACAO/o-que-e-o-nexus-construct.md", "00_CIVILIZACAO/identidade/o-que-e-o-nexus-construct.md"),
    MoveSpec("00_CIVILIZACAO/contexto-resumido-projeto.md", "00_CIVILIZACAO/identidade/contexto-resumido-projeto.md"),
    MoveSpec("00_CIVILIZACAO/guia-geral-projeto.md", "00_CIVILIZACAO/identidade/guia-geral-projeto.md"),
    MoveSpec("00_CIVILIZACAO/comunidade-nexus-construct.md", "00_CIVILIZACAO/identidade/comunidade-nexus-construct.md"),
    MoveSpec("00_CIVILIZACAO/roadmap.md", "00_CIVILIZACAO/identidade/roadmap.md"),
    MoveSpec("00_CIVILIZACAO/cosmologia-completa.md", "00_CIVILIZACAO/cosmologia/cosmologia-completa.md"),
    MoveSpec("00_CIVILIZACAO/tres-pilares-metodologicos.md", "00_CIVILIZACAO/cosmologia/tres-pilares-metodologicos.md"),
    MoveSpec("00_CIVILIZACAO/tres-camadas-de-conhecimento.md", "00_CIVILIZACAO/cosmologia/tres-camadas-de-conhecimento.md"),
    MoveSpec("00_CIVILIZACAO/deus-ex-machina-ceo-programas.md", "00_CIVILIZACAO/cosmologia/deus-ex-machina-ceo-programas.md"),
    MoveSpec("00_CIVILIZACAO/agentes.md", "00_CIVILIZACAO/agentes/agentes.md"),
    MoveSpec("00_CIVILIZACAO/pessoas-agentes.md", "00_CIVILIZACAO/agentes/pessoas-agentes.md"),
    MoveSpec("00_CIVILIZACAO/onboarding-e-buddy-system.md", "00_CIVILIZACAO/agentes/onboarding-e-buddy-system.md"),
    MoveSpec("00_CIVILIZACAO/ciclos-morte-renascimento.md", "00_CIVILIZACAO/agentes/ciclos-morte-renascimento.md"),
    MoveSpec("00_CIVILIZACAO/kage-bunshin.md", "00_CIVILIZACAO/agentes/kage-bunshin.md"),
    MoveSpec("00_CIVILIZACAO/neurociencia-fundacional.md", "00_CIVILIZACAO/neuro/neurociencia-fundacional.md"),
    MoveSpec("00_CIVILIZACAO/neurodiversidade.md", "00_CIVILIZACAO/neuro/neurodiversidade.md"),
    MoveSpec("00_CIVILIZACAO/neuroplasticidade-artificial.md", "00_CIVILIZACAO/neuro/neuroplasticidade-artificial.md"),
    MoveSpec("00_CIVILIZACAO/arquitetura-neural-tecnica.md", "00_CIVILIZACAO/neuro/arquitetura-neural-tecnica.md"),
    MoveSpec("00_CIVILIZACAO/biblioteca-viva.md", "00_CIVILIZACAO/neuro/biblioteca-viva.md"),
    MoveSpec("00_CIVILIZACAO/arquitetura-distribuida-e-escalabilidade.md", "00_CIVILIZACAO/arquitetura/arquitetura-distribuida-e-escalabilidade.md"),
    MoveSpec("00_CIVILIZACAO/mapa-tecnologico-completo.md", "00_CIVILIZACAO/arquitetura/mapa-tecnologico-completo.md"),
    MoveSpec("00_CIVILIZACAO/visao-tecnica-sistema.md", "00_CIVILIZACAO/arquitetura/visao-tecnica-sistema.md"),
    MoveSpec("00_CIVILIZACAO/pixel-agents-e-ferramentas.md", "00_CIVILIZACAO/arquitetura/pixel-agents-e-ferramentas.md"),
    MoveSpec("00_CIVILIZACAO/skills-relevantes.md", "00_CIVILIZACAO/arquitetura/skills-relevantes.md"),
    MoveSpec("00_CIVILIZACAO/matriz-responsabilidade-atomica.md", "00_CIVILIZACAO/arquitetura/matriz-responsabilidade-atomica.md"),
    MoveSpec("00_CIVILIZACAO/a-empresa.md", "00_CIVILIZACAO/negocios/a-empresa.md"),
    MoveSpec("00_CIVILIZACAO/arquitetura-negocios-e-vilas.md", "00_CIVILIZACAO/negocios/arquitetura-negocios-e-vilas.md"),
    MoveSpec("00_CIVILIZACAO/catalogo-funcoes-e-matriz-negocios.md", "00_CIVILIZACAO/negocios/catalogo-funcoes-e-matriz-negocios.md"),
    MoveSpec("00_CIVILIZACAO/continuidade-de-negocio.md", "00_CIVILIZACAO/negocios/continuidade-de-negocio.md"),
    MoveSpec("00_CIVILIZACAO/dashboards-por-negocio.md", "00_CIVILIZACAO/negocios/dashboards-por-negocio.md"),
    MoveSpec("00_CIVILIZACAO/visualizacao-do-mundo.md", "00_CIVILIZACAO/mundo/visualizacao-do-mundo.md"),
    MoveSpec("00_CIVILIZACAO/jogo-demo.md", "00_CIVILIZACAO/mundo/jogo-demo.md"),
    MoveSpec("00_CIVILIZACAO/rituais-animacoes-e-cerimonias.md", "00_CIVILIZACAO/mundo/rituais-animacoes-e-cerimonias.md"),
    MoveSpec("00_CIVILIZACAO/bootstrap-civilizacao.md", "00_CIVILIZACAO/implantacao/bootstrap-civilizacao.md"),
    MoveSpec("00_CIVILIZACAO/plano-implementacao-fundador.md", "00_CIVILIZACAO/implantacao/plano-implementacao-fundador.md"),
    MoveSpec("00_CIVILIZACAO/plano-implementacao-revisado-fundadores.md", "00_CIVILIZACAO/implantacao/plano-implementacao-revisado-fundadores.md"),
    MoveSpec("00_CIVILIZACAO/setup-ambiente-claude-code.md", "00_CIVILIZACAO/implantacao/setup-ambiente-claude-code.md"),
    MoveSpec("00_CIVILIZACAO/instrucoes-claude-code.md", "00_CIVILIZACAO/diretrizes/instrucoes-claude-code.md"),
    MoveSpec("00_CIVILIZACAO/instrucao-44-setup-ecossistema.md", "00_CIVILIZACAO/diretrizes/instrucao-44-setup-ecossistema.md"),
    MoveSpec("00_CIVILIZACAO/instrucao-45-cto-nexus-e-skills.md", "00_CIVILIZACAO/diretrizes/instrucao-45-cto-nexus-e-skills.md"),
    MoveSpec("00_CIVILIZACAO/instrucoes-14-21-ecossistema.md", "00_CIVILIZACAO/diretrizes/instrucoes-14-21-ecossistema.md"),
    MoveSpec("00_CIVILIZACAO/instrucoes-22-29-prioridade-media.md", "00_CIVILIZACAO/diretrizes/instrucoes-22-29-prioridade-media.md"),
    MoveSpec("00_CIVILIZACAO/instrucoes-30-33-prioridade-baixa.md", "00_CIVILIZACAO/diretrizes/instrucoes-30-33-prioridade-baixa.md"),
    MoveSpec("00_CIVILIZACAO/instrucoes-34-43-lacunas-finais.md", "00_CIVILIZACAO/diretrizes/instrucoes-34-43-lacunas-finais.md"),
)

TEXT_SUFFIXES = {".md", ".canvas", ".json", ".ajson"}


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _vault_root(repo_root: Path) -> Path:
    for candidate in (repo_root / "Vault", repo_root / "vault"):
        if candidate.exists():
            return candidate
    raise FileNotFoundError("Vault root not found")


def _iter_text_files(repo_root: Path, vault_root: Path) -> list[Path]:
    files: list[Path] = []
    scan_roots = [vault_root, repo_root / ".github"]
    for scan_root in scan_roots:
        if not scan_root.exists():
            continue
        for path in scan_root.rglob("*"):
            if path.is_file() and path.suffix.lower() in TEXT_SUFFIXES:
                files.append(path)
    return files


def _replacement_pairs() -> list[tuple[str, str]]:
    pairs: list[tuple[str, str]] = []
    for spec in MOVE_SPECS:
        old_md = spec.source.replace("\\", "/")
        new_md = spec.target.replace("\\", "/")
        pairs.append((old_md, new_md))
        if old_md.endswith(".md") and new_md.endswith(".md"):
            pairs.append((old_md[:-3], new_md[:-3]))
    pairs.sort(key=lambda item: len(item[0]), reverse=True)
    return pairs


def _replace_references(path: Path, replacements: list[tuple[str, str]]) -> int:
    original = path.read_text(encoding="utf-8")
    updated = original
    count = 0
    for old, new in replacements:
        if old.endswith(".md"):
            hits = updated.count(old)
            if hits:
                updated = updated.replace(old, new)
                count += hits
            continue

        pattern = re.compile(re.escape(old) + r"(?!/)")
        updated, hits = pattern.subn(new, updated)
        count += hits

    for old, new in (("00_CIVILIZACAO/agentes/agentes/", "00_CIVILIZACAO/agentes/"),):
        hits = updated.count(old)
        if hits:
            updated = updated.replace(old, new)
            count += hits

    if updated != original:
        path.write_text(updated, encoding="utf-8")
    return count


def _ensure_targets_available(vault_root: Path) -> None:
    for spec in MOVE_SPECS:
        source_path = vault_root / Path(spec.source)
        target_path = vault_root / Path(spec.target)
        if not source_path.exists():
            raise FileNotFoundError(f"Source not found: {source_path}")
        if target_path.exists():
            raise FileExistsError(f"Target already exists: {target_path}")


def _move_files(vault_root: Path) -> None:
    for spec in MOVE_SPECS:
        source_path = vault_root / Path(spec.source)
        target_path = vault_root / Path(spec.target)
        target_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(source_path), str(target_path))


def main() -> int:
    parser = argparse.ArgumentParser(description="Reorganize Vault/00_CIVILIZACAO taxonomy")
    parser.add_argument("--apply", action="store_true", help="Apply the reorganization")
    parser.add_argument("--repair-only", action="store_true", help="Only rewrite references and normalize paths")
    args = parser.parse_args()

    repo_root = _repo_root()
    vault_root = _vault_root(repo_root)
    replacements = _replacement_pairs()

    if not args.apply and not args.repair_only:
        print(f"Planned moves: {len(MOVE_SPECS)}")
        for spec in MOVE_SPECS:
            print(f"- {spec.source} -> {spec.target}")
        return 0

    if args.apply:
        _ensure_targets_available(vault_root)
        _move_files(vault_root)

    total_replacements = 0
    touched_files = 0
    for path in _iter_text_files(repo_root, vault_root):
        replacements_in_file = _replace_references(path, replacements)
        if replacements_in_file:
            total_replacements += replacements_in_file
            touched_files += 1

    print(f"Moved files: {len(MOVE_SPECS) if args.apply else 0}")
    print(f"Updated files: {touched_files}")
    print(f"Replacements: {total_replacements}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())