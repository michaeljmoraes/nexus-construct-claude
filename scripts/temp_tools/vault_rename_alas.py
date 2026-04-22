"""
vault_rename_alas.py
Renomeia cada indice.md das alas da Biblioteca para o nome curto da ala.
Atualiza todos os wikilinks no vault.
"""
import re
from pathlib import Path

VAULT = Path("C:/dev/ai-projects/nexus-construct/Vault")

# ala_dir -> novo nome do arquivo (sem .md)
RENAMES = {
    "03_BIBLIOTECA/ala-01-ia-e-ferramentas":     "ia-e-ferramentas",
    "03_BIBLIOTECA/ala-02-metodologias-dev":      "metodologias-dev",
    "03_BIBLIOTECA/ala-03-metodologias-negocios": "metodologias-negocios",
    "03_BIBLIOTECA/ala-04-inovacao-e-tendencias": "inovacao-e-tendencias",
    "03_BIBLIOTECA/ala-05-comportamento-humano":  "comportamento-humano",
    "03_BIBLIOTECA/ala-06-lideranca-e-cultura":   "lideranca-e-cultura",
    "03_BIBLIOTECA/ala-07-filosofia-e-sabedoria": "filosofia-e-sabedoria",
    "03_BIBLIOTECA/ala-08-dados-metricas-e-ciencia": "dados-metricas-e-ciencia",
}

# Build substitution pairs: old wikilink text -> new wikilink text
def build_pairs(renames):
    pairs = []
    for ala_dir, new_name in renames.items():
        old = f"[[{ala_dir}/indice]]"
        new = f"[[{ala_dir}/{new_name}]]"
        pairs.append((old, new))
    return pairs

def update_md_files(pairs):
    changed = 0
    for md in VAULT.rglob("*.md"):
        text = md.read_text(encoding="utf-8")
        new_text = text
        for old, new in pairs:
            new_text = new_text.replace(old, new)
        if new_text != text:
            md.write_text(new_text, encoding="utf-8")
            changed += 1
    return changed

def rename_files(renames):
    renamed = 0
    for ala_dir, new_name in renames.items():
        old_path = VAULT / ala_dir / "indice.md"
        new_path = VAULT / ala_dir / f"{new_name}.md"
        if old_path.exists():
            old_path.rename(new_path)
            print(f"  RENAMED: {ala_dir}/indice.md -> {new_name}.md")
            renamed += 1
        else:
            print(f"  SKIP (not found): {old_path}")
    return renamed

if __name__ == "__main__":
    print("=== Rename ala indice.md files ===\n")
    pairs = build_pairs(RENAMES)

    print("[1] Updating wikilinks...")
    md_changed = update_md_files(pairs)
    print(f"    {md_changed} file(s) updated\n")

    print("[2] Renaming files...")
    renamed = rename_files(RENAMES)
    print(f"    {renamed} file(s) renamed\n")

    print(f"RENAMED {renamed}")
    print(f"MD_UPDATED {md_changed}")
