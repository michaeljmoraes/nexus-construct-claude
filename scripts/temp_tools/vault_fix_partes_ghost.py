"""
vault_fix_partes_ghost.py
Elimina de vez os fantasmas do 'partes/' no vault.

Causas raiz:
1. Untitled.canvas — 43 nodes com paths "00_CIVILIZACAO/partes/*" (não atualizado no flatten anterior)
2. 00_CIVILIZACAO/partes/indice-partes.md — wikilinks apontando para partes/parte-xx-*
3. .github/copilot-instructions.md — referência ao path antigo

Ações:
A) Untitled.canvas: replace "00_CIVILIZACAO/partes/" → "00_CIVILIZACAO/"
B) indice-partes.md: mover para 00_CIVILIZACAO/, corrigir todos os links
C) Deletar pasta partes/ (agora vazia)
D) copilot-instructions.md: corrigir referência ao path antigo
"""

import re
import shutil
from pathlib import Path

VAULT = Path(r"C:\dev\ai-projects\nexus-construct\Vault")
REPO  = Path(r"C:\dev\ai-projects\nexus-construct")

# ────────────────────────────────────────────────────────────────
# A) Untitled.canvas — substituição simples de string no JSON
# ────────────────────────────────────────────────────────────────
canvas_path = VAULT / "Untitled.canvas"
canvas_text = canvas_path.read_text(encoding="utf-8")
count_before = canvas_text.count("00_CIVILIZACAO/partes/")
canvas_text = canvas_text.replace("00_CIVILIZACAO/partes/", "00_CIVILIZACAO/")
canvas_path.write_text(canvas_text, encoding="utf-8")
print(f"[canvas] Untitled.canvas: {count_before} ocorrências corrigidas")

# ────────────────────────────────────────────────────────────────
# B) indice-partes.md — corrigir links e mover para 00_CIVILIZACAO/
# ────────────────────────────────────────────────────────────────
src = VAULT / "00_CIVILIZACAO" / "partes" / "indice-partes.md"
dst = VAULT / "00_CIVILIZACAO" / "indice-partes.md"

text = src.read_text(encoding="utf-8")

# [[NEXUS-VAULT-INDEX]] → [[mapa-geral]]
text = text.replace("[[NEXUS-VAULT-INDEX]]", "[[mapa-geral]]")

# [[03_BIBLIOTECA/indice-alas]] → [[03_BIBLIOTECA/biblioteca]]
text = text.replace("[[03_BIBLIOTECA/indice-alas]]", "[[03_BIBLIOTECA/biblioteca]]")

# [[00_CIVILIZACAO/partes/parte-xx-*]] → [[00_CIVILIZACAO/parte-xx-*]]
links_fixed = 0
def fix_parts_link(m):
    global links_fixed
    links_fixed += 1
    return m.group(0).replace("00_CIVILIZACAO/partes/", "00_CIVILIZACAO/")

text = re.sub(r'\[\[00_CIVILIZACAO/partes/[^\]]+\]\]', fix_parts_link, text)

dst.write_text(text, encoding="utf-8")
src.unlink()
print(f"[indice] indice-partes.md: {links_fixed} links corrigidos, arquivo movido para 00_CIVILIZACAO/")

# ────────────────────────────────────────────────────────────────
# C) Deletar pasta partes/ (deve estar vazia agora)
# ────────────────────────────────────────────────────────────────
partes_dir = VAULT / "00_CIVILIZACAO" / "partes"
remaining = list(partes_dir.iterdir()) if partes_dir.exists() else []
if not remaining:
    shutil.rmtree(partes_dir)
    print(f"[rmdir] partes/ removida")
else:
    print(f"[AVISO] partes/ ainda tem {len(remaining)} arquivo(s): {[f.name for f in remaining]}")

# ────────────────────────────────────────────────────────────────
# D) .github/copilot-instructions.md — corrigir referência ao path antigo
# ────────────────────────────────────────────────────────────────
ci_path = REPO / ".github" / "copilot-instructions.md"
ci_text = ci_path.read_text(encoding="utf-8")
old_ref = "vault/00_CIVILIZACAO/partes/indice-partes.md"
new_ref = "vault/00_CIVILIZACAO/indice-partes.md"
if old_ref in ci_text:
    ci_text = ci_text.replace(old_ref, new_ref)
    ci_path.write_text(ci_text, encoding="utf-8")
    print(f"[ci] copilot-instructions.md: path corrigido")
else:
    print(f"[ci] copilot-instructions.md: path não encontrado (talvez já esteja correto)")

# ────────────────────────────────────────────────────────────────
# Validação final
# ────────────────────────────────────────────────────────────────
print("\n=== Validação ===")
# Verificar se partes/ sumiu
partes_exists = (VAULT / "00_CIVILIZACAO" / "partes").exists()
print(f"partes/ existe: {partes_exists}")

# Verificar indice-partes.md no lugar certo
indice_ok = (VAULT / "00_CIVILIZACAO" / "indice-partes.md").exists()
print(f"00_CIVILIZACAO/indice-partes.md: {indice_ok}")

# Verificar se ainda há refs a partes/ no vault (excluindo .obsidian e .smart-env)
stale_count = 0
for f in VAULT.rglob("*.md"):
    parts_rel = f.relative_to(VAULT).parts
    if ".obsidian" in parts_rel or ".smart-env" in parts_rel:
        continue
    if "00_CIVILIZACAO/partes/" in f.read_text(encoding="utf-8", errors="ignore"):
        print(f"  STALE: {f.relative_to(VAULT)}")
        stale_count += 1
for f in VAULT.rglob("*.canvas"):
    if "00_CIVILIZACAO/partes/" in f.read_text(encoding="utf-8", errors="ignore"):
        print(f"  STALE canvas: {f.relative_to(VAULT)}")
        stale_count += 1

if stale_count == 0:
    print("STALE REFS: 0 — limpo!")
else:
    print(f"STALE REFS: {stale_count} arquivo(s) ainda têm refs antigas")
