"""
vault_flatten_partes.py
Move todos os arquivos de Vault/00_CIVILIZACAO/partes/ para Vault/00_CIVILIZACAO/
e atualiza todos os wikilinks (md + canvas).
"""
import json
import re
from pathlib import Path

VAULT = Path("C:/dev/ai-projects/nexus-construct/Vault")
SRC_DIR = VAULT / "00_CIVILIZACAO" / "partes"
DST_DIR = VAULT / "00_CIVILIZACAO"

def build_pairs():
    """Gera pares (old_link_prefix, new_link_prefix) para substituição."""
    return [
        ("00_CIVILIZACAO/partes/", "00_CIVILIZACAO/"),
    ]

def update_md_files(pairs):
    changed = 0
    for md in VAULT.rglob("*.md"):
        text = md.read_text(encoding="utf-8")
        new_text = text
        for old_prefix, new_prefix in pairs:
            new_text = new_text.replace(old_prefix, new_prefix)
        if new_text != text:
            md.write_text(new_text, encoding="utf-8")
            changed += 1
    return changed

def update_canvas_files(pairs):
    changed = 0
    for canvas in VAULT.rglob("*.canvas"):
        text = canvas.read_text(encoding="utf-8")
        new_text = text
        for old_prefix, new_prefix in pairs:
            new_text = new_text.replace(old_prefix, new_prefix)
        if new_text != text:
            canvas.write_text(new_text, encoding="utf-8")
            changed += 1
    return changed

def move_files():
    moved = 0
    skipped = []
    for f in SRC_DIR.iterdir():
        if f.is_file():
            dst = DST_DIR / f.name
            if dst.exists():
                skipped.append(f.name)
            else:
                f.rename(dst)
                print(f"  MOVED: {f.name}")
                moved += 1
    return moved, skipped

def remove_src_dir():
    # Remove apenas se vazio
    remaining = list(SRC_DIR.iterdir()) if SRC_DIR.exists() else []
    if SRC_DIR.exists() and not remaining:
        SRC_DIR.rmdir()
        print(f"  REMOVED dir: {SRC_DIR.name}")
        return True
    elif remaining:
        print(f"  WARNING: partes/ still has {len(remaining)} file(s) — not removed")
    return False

if __name__ == "__main__":
    print("=== Flatten 00_CIVILIZACAO/partes/ ===\n")
    pairs = build_pairs()

    print("[1] Updating wikilinks in .md files...")
    md_changed = update_md_files(pairs)
    print(f"    {md_changed} file(s) updated\n")

    print("[2] Updating references in .canvas files...")
    canvas_changed = update_canvas_files(pairs)
    print(f"    {canvas_changed} file(s) updated\n")

    print("[3] Moving files...")
    moved, skipped = move_files()
    print(f"    {moved} file(s) moved")
    if skipped:
        print(f"    SKIPPED (already exists): {skipped}\n")

    print("\n[4] Removing empty partes/ dir...")
    remove_src_dir()

    print(f"\nDONE: moved={moved}, md_updated={md_changed}, canvas_updated={canvas_changed}")
