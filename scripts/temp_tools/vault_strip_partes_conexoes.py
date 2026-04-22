"""
vault_strip_partes_conexoes.py
Remove a linha 'Conexoes:' genérica de todas as parte-*.md.
Essas notas são conteúdo, não hubs — o único link que precisam é
'de volta' ao índice pai (civilizacao.md), que já existe via estrutura.
Também corrige o encoding mojibake nos Resumos.
"""
import re
from pathlib import Path

VAULT = Path("C:/dev/ai-projects/nexus-construct/Vault")
PARTES_DIR = VAULT / "00_CIVILIZACAO" / "partes"

# Linhas boilerplate a remover das partes
STRIP_PATTERNS = [
    # generic Conexoes line pointing to the 3 mega-hubs
    r'^Conexoes:.*\[\[03_BIBLIOTECA/biblioteca\]\].*\n',
    # fontes line with .md extension (Obsidian wikilinks shouldn't have .md)
    # we'll also clean those up
]

# Mojibake fixes
MOJIBAKE = [
    ("canÃ´nica", "canônica"),
    ("organizaÃ§Ã£o", "organização"),
    ("conteÃºdo", "conteúdo"),
]

changed = 0
for md in sorted(PARTES_DIR.glob("parte-*.md")):
    text = md.read_text(encoding="utf-8")
    new = text

    # remove the generic Conexoes line
    new = re.sub(r'^Conexoes:.*biblioteca.*\n?', '', new, flags=re.MULTILINE)

    # remove .md extension from wikilinks (Obsidian canonical form)
    new = re.sub(r'(\[\[[^\]]+?)\.md(\]\])', r'\1\2', new)

    # fix mojibake
    for bad, good in MOJIBAKE:
        new = new.replace(bad, good)

    # add back-link to civilizacao as single Conexoes line (neat, one link)
    # Insert after the Fontes: line if not already present
    if "[[00_CIVILIZACAO/partes/civilizacao]]" not in new:
        new = re.sub(
            r'(Fontes:.*\n)',
            r'\1\nConexoes: [[00_CIVILIZACAO/partes/civilizacao]]\n',
            new,
        )

    # remove double blank lines left by strip
    new = re.sub(r'\n{3,}', '\n\n', new)

    if new != text:
        md.write_text(new, encoding="utf-8")
        changed += 1

print(f"PARTES_FIXED {changed}")
