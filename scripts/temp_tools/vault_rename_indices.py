"""
vault_rename_indices.py
Renomeia arquivos-índice do Vault para nomes legíveis e atualiza todos os wikilinks.
"""
import os
import re
import json
from pathlib import Path

VAULT = Path("C:/dev/ai-projects/nexus-construct/Vault")

# Mapa: caminho relativo ao VAULT (sem .md) -> novo nome de arquivo (sem .md)
# Mantemos o diretório; apenas o nome do arquivo muda.
RENAMES: dict[str, str] = {
    "00_CIVILIZACAO/partes/indice-partes":   "civilizacao",
    "01_AGENTES/indice-agentes-vault":       "agentes",
    "02_EGREGOR/indice-egregor-vault":       "egregor",
    "03_BIBLIOTECA/indice-alas":             "biblioteca",
    "04_INFRA/indice-infra-vault":           "infraestrutura",
    "05_PLANOS/indice-planos-vault":         "planos",
    "foundation/indice-fontes-historicas":   "fontes-historicas",
    "vilas/indice-vilas":                    "vilas",
}

# Novos títulos H1 para os arquivos renomeados
NEW_TITLES: dict[str, str] = {
    "civilizacao":      "# Civilização — Partes do Conhecimento",
    "agentes":          "# Agentes",
    "egregor":          "# Egregor — Memória Coletiva",
    "biblioteca":       "# Biblioteca Viva",
    "infraestrutura":   "# Infraestrutura",
    "planos":           "# Planos & Sprints",
    "fontes-historicas":"# Fontes Históricas",
    "vilas":            "# Vilas",
}

def build_link_map(renames: dict[str, str]) -> list[tuple[str, str]]:
    """Gera pares (padrão-antigo, substituto) para wikilinks."""
    pairs: list[tuple[str, str]] = []
    for old_rel, new_name in renames.items():
        old_dir = str(Path(old_rel).parent).replace("\\", "/")
        old_base = Path(old_rel).name

        new_full = f"{old_dir}/{new_name}" if old_dir != "." else new_name
        new_full = new_full.lstrip("/")

        # 1. [[dir/old_base]] ou [[dir/old_base|alias]]
        pairs.append((
            rf'\[\[{re.escape(old_rel)}(\|[^\]]+)?\]\]',
            lambda m, nf=new_full: f"[[{nf}{m.group(1) or ''}]]"
        ))
        # 2. [[old_base]] ou [[old_base|alias]] (sem path)
        pairs.append((
            rf'\[\[{re.escape(old_base)}(\|[^\]]+)?\]\]',
            lambda m, nb=new_name: f"[[{nb}{m.group(1) or ''}]]"
        ))
    return pairs


def update_md_files(pairs: list[tuple[str, str]]) -> int:
    changed = 0
    for md in VAULT.rglob("*.md"):
        text = md.read_text(encoding="utf-8")
        new_text = text
        for pattern, replacement in pairs:
            new_text = re.sub(pattern, replacement, new_text)
        if new_text != text:
            md.write_text(new_text, encoding="utf-8")
            changed += 1
    return changed


def update_canvas_files(renames: dict[str, str]) -> int:
    changed = 0
    for canvas in VAULT.rglob("*.canvas"):
        raw = canvas.read_text(encoding="utf-8")
        data = json.loads(raw)
        modified = False
        if "nodes" in data:
            for node in data["nodes"]:
                if node.get("type") == "file" and "file" in node:
                    path = node["file"]
                    # normalise separators
                    path_norm = path.replace("\\", "/")
                    # strip Vault prefix if present
                    for old_rel, new_name in renames.items():
                        old_base = Path(old_rel).name
                        old_dir = str(Path(old_rel).parent).replace("\\", "/")
                        new_rel = f"{old_dir}/{new_name}.md" if old_dir != "." else f"{new_name}.md"
                        # match full relative path
                        if path_norm.endswith(f"{old_rel}.md") or path_norm == f"{old_rel}.md":
                            node["file"] = new_rel
                            modified = True
                        # match basename only
                        elif Path(path_norm).stem == old_base:
                            node["file"] = str(Path(path_norm).parent / f"{new_name}.md").replace("\\", "/")
                            modified = True
        if modified:
            canvas.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            changed += 1
    return changed


def update_h1_in_file(file_path: Path, new_title: str) -> None:
    text = file_path.read_text(encoding="utf-8")
    # Replace first H1 line if present, else prepend
    lines = text.splitlines(keepends=True)
    for i, line in enumerate(lines):
        if line.startswith("# "):
            lines[i] = new_title + "\n"
            file_path.write_text("".join(lines), encoding="utf-8")
            return
    # No H1 found — prepend
    file_path.write_text(new_title + "\n\n" + text, encoding="utf-8")


def rename_files(renames: dict[str, str]) -> int:
    renamed = 0
    for old_rel, new_name in renames.items():
        old_path = VAULT / (old_rel + ".md")
        new_path = old_path.parent / (new_name + ".md")
        if old_path.exists():
            if new_path.exists():
                print(f"  SKIP (already exists): {new_path.name}")
                continue
            old_path.rename(new_path)
            # Update H1 title
            if new_name in NEW_TITLES:
                update_h1_in_file(new_path, NEW_TITLES[new_name])
            print(f"  RENAMED: {old_path.name} -> {new_path.name}")
            renamed += 1
        else:
            print(f"  NOT FOUND: {old_path}")
    return renamed


if __name__ == "__main__":
    print("=== Vault Rename: índices → nomes legíveis ===\n")

    pairs = build_link_map(RENAMES)

    print("[1] Atualizando wikilinks em arquivos .md ...")
    md_changed = update_md_files(pairs)
    print(f"    {md_changed} arquivo(s) .md modificado(s)\n")

    print("[2] Atualizando referências em arquivos .canvas ...")
    canvas_changed = update_canvas_files(RENAMES)
    print(f"    {canvas_changed} arquivo(s) .canvas modificado(s)\n")

    print("[3] Renomeando arquivos ...")
    renamed = rename_files(RENAMES)
    print(f"    {renamed} arquivo(s) renomeado(s)\n")

    print("=== Concluído ===")
    print(f"RENAMED {renamed}")
    print(f"MD_UPDATED {md_changed}")
    print(f"CANVAS_UPDATED {canvas_changed}")
