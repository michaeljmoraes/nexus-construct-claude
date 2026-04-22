"""
vault_rename_top.py
Renomeia NEXUS-VAULT-INDEX.md -> mapa-geral.md e 00_DASHBOARD.md -> painel.md
Atualiza todos os wikilinks no vault.
"""
from pathlib import Path

VAULT = Path("C:/dev/ai-projects/nexus-construct/Vault")

PAIRS = [
    # (old_wikilink_stem, new_wikilink_stem, old_filename, new_filename)
    ("NEXUS-VAULT-INDEX", "mapa-geral", "NEXUS-VAULT-INDEX.md", "mapa-geral.md"),
    ("00_DASHBOARD",      "painel",     "00_DASHBOARD.md",       "painel.md"),
]

def update_links():
    changed = 0
    for md in VAULT.rglob("*.md"):
        text = md.read_text(encoding="utf-8")
        new_text = text
        for old_stem, new_stem, _, _ in PAIRS:
            new_text = new_text.replace(f"[[{old_stem}]]", f"[[{new_stem}]]")
        if new_text != text:
            md.write_text(new_text, encoding="utf-8")
            changed += 1
    # also update canvas files
    for canvas in VAULT.rglob("*.canvas"):
        text = canvas.read_text(encoding="utf-8")
        new_text = text
        for old_stem, new_stem, _, _ in PAIRS:
            new_text = new_text.replace(old_stem, new_stem)
        if new_text != text:
            canvas.write_text(new_text, encoding="utf-8")
            changed += 1
    return changed

def rename_files():
    renamed = 0
    for _, _, old_file, new_file in PAIRS:
        old = VAULT / old_file
        new = VAULT / new_file
        if old.exists():
            old.rename(new)
            print(f"  RENAMED: {old_file} -> {new_file}")
            renamed += 1
        else:
            print(f"  SKIP (not found): {old_file}")
    return renamed

if __name__ == "__main__":
    print("=== Rename top-level vault files ===\n")
    print("[1] Updating wikilinks...")
    changed = update_links()
    print(f"    {changed} file(s) updated\n")

    print("[2] Renaming files...")
    renamed = rename_files()
    print(f"\nDONE: renamed={renamed}, links_updated={changed}")
