"""
vault_rename_partes.py
Remove prefixo parte-XX- dos 41 arquivos em 00_CIVILIZACAO/
e atualiza todos os wikilinks e canvas referenciadores.
"""
import re
import shutil
from pathlib import Path

VAULT = Path(r"C:\dev\ai-projects\nexus-construct\Vault")
REPO  = Path(r"C:\dev\ai-projects\nexus-construct")
CIVC  = VAULT / "00_CIVILIZACAO"

# ── 1. Montar mapeamento old_stem → new_stem ─────────────────────
mapping = {}  # "parte-01-o-que-e-o-nexus-construct" → "o-que-e-o-nexus-construct"
for f in sorted(CIVC.glob("parte-*.md")):
    new_stem = re.sub(r"^parte-\d+-", "", f.stem)
    mapping[f.stem] = new_stem

# Também considera wikilinks sem prefixo de pasta, ex: [[parte-36-...]]
# e wikilinks com prefixo 00_CIVILIZACAO/parte-36-...

# ── 2. Atualizar conteúdo de todos os .md e .canvas do vault ─────
SKIP = {".obsidian", ".smart-env"}

def fix_text(txt: str) -> str:
    """Substitui todas as ocorrências de stems antigos pelos novos."""
    for old, new in mapping.items():
        # [[00_CIVILIZACAO/parte-XX-slug]] → [[00_CIVILIZACAO/slug]]
        txt = txt.replace(f"[[00_CIVILIZACAO/{old}]]", f"[[00_CIVILIZACAO/{new}]]")
        txt = txt.replace(f"[[00_CIVILIZACAO/{old}|", f"[[00_CIVILIZACAO/{new}|")
        # [[parte-XX-slug]] → [[slug]]  (wikilink curto)
        txt = txt.replace(f"[[{old}]]", f"[[{new}]]")
        txt = txt.replace(f"[[{old}|", f"[[{new}|")
    return txt

def fix_canvas(txt: str) -> str:
    """Substitui paths no JSON do canvas."""
    for old, new in mapping.items():
        txt = txt.replace(f"00_CIVILIZACAO/{old}.md", f"00_CIVILIZACAO/{new}.md")
        # também substituição sem prefixo de pasta
        txt = txt.replace(f"/{old}.md", f"/{new}.md")
    return txt

files_updated = 0
for f in VAULT.rglob("*"):
    if not f.is_file():
        continue
    if any(s in f.parts for s in SKIP):
        continue
    if f.suffix == ".md":
        txt = f.read_text(encoding="utf-8", errors="ignore")
        new_txt = fix_text(txt)
        if new_txt != txt:
            f.write_text(new_txt, encoding="utf-8")
            print(f"  [md]     {f.relative_to(VAULT)}")
            files_updated += 1
    elif f.suffix == ".canvas":
        txt = f.read_text(encoding="utf-8", errors="ignore")
        new_txt = fix_canvas(txt)
        if new_txt != txt:
            f.write_text(new_txt, encoding="utf-8")
            print(f"  [canvas] {f.relative_to(VAULT)}")
            files_updated += 1

# Também copilot-instructions.md no repositório
ci = REPO / ".github" / "copilot-instructions.md"
txt = ci.read_text(encoding="utf-8")
new_txt = fix_text(txt)
if new_txt != txt:
    ci.write_text(new_txt, encoding="utf-8")
    print(f"  [repo]   .github/copilot-instructions.md")
    files_updated += 1

print(f"\nArquivos de referência atualizados: {files_updated}")

# ── 3. Renomear os 41 arquivos ────────────────────────────────────
renamed = 0
for f in sorted(CIVC.glob("parte-*.md")):
    new_stem = re.sub(r"^parte-\d+-", "", f.stem)
    new_path = f.parent / (new_stem + ".md")
    f.rename(new_path)
    renamed += 1

print(f"Arquivos renomeados: {renamed}")

# ── 4. Validação ─────────────────────────────────────────────────
print("\n=== Validação ===")
remaining_old = list(CIVC.glob("parte-*.md"))
print(f"parte-XX files restantes: {len(remaining_old)}")

stale = []
for f in VAULT.rglob("*.md"):
    if any(s in f.parts for s in SKIP): continue
    if re.search(r"parte-\d+", f.read_text(encoding="utf-8", errors="ignore")):
        stale.append(str(f.relative_to(VAULT)))
for f in VAULT.rglob("*.canvas"):
    if re.search(r"parte-\d+", f.read_text(encoding="utf-8", errors="ignore")):
        stale.append(str(f.relative_to(VAULT)))

if stale:
    print(f"Stale refs restantes ({len(stale)}):")
    for s in stale: print(f"  {s}")
else:
    print("Stale refs: 0 — limpo!")
