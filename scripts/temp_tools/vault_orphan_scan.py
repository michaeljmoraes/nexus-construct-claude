"""Audit orphan notes and canvas node references inside Vault."""

from __future__ import annotations

import json
import re
from pathlib import Path


def main() -> int:
    root = Path("Vault")
    md_files = sorted(root.rglob("*.md"))
    md_rel = [p.relative_to(root).as_posix() for p in md_files]
    md_set = set(md_rel)

    link_re = re.compile(r"\[\[([^\]|#]+)")
    inbound: dict[str, set[str]] = {k: set() for k in md_rel}

    for path in md_files:
        src = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8", errors="ignore")
        for raw in link_re.findall(text):
            target_raw = raw.strip().replace("\\", "/").lstrip("./")
            pp = Path(target_raw)
            candidates: list[str]
            if pp.suffix:
                candidates = [pp.as_posix()]
            else:
                candidates = [f"{pp.as_posix()}.md", pp.as_posix()]

            resolved = None
            for cand in candidates:
                if cand in md_set:
                    resolved = cand
                    break

            if resolved is None:
                stem = Path(target_raw).name.lower()
                matches = [m for m in md_rel if Path(m).stem.lower() == stem]
                if len(matches) == 1:
                    resolved = matches[0]

            if resolved is not None:
                inbound.setdefault(resolved, set()).add(src)

    orphan_notes = [
        note
        for note, refs in inbound.items()
        if not refs and note not in {"NEXUS-VAULT-INDEX.md", "00_DASHBOARD.md", "Welcome.md"}
    ]

    canvas_issues: list[tuple[str, str]] = []
    for canvas in sorted(root.rglob("*.canvas")):
        canvas_rel = canvas.relative_to(root).as_posix()
        try:
            data = json.loads(canvas.read_text(encoding="utf-8", errors="ignore"))
        except Exception as exc:  # pragma: no cover
            canvas_issues.append((canvas_rel, f"parse_error:{exc}"))
            continue

        for node in data.get("nodes", []):
            if node.get("type") != "file" or "file" not in node:
                continue
            target = (canvas.parent / Path(node["file"]))
            if not target.exists():
                canvas_issues.append((canvas_rel, node["file"]))

    legacy_paths = ["agentes/", "biblioteca/", "cronologia/", "egregor/", "foundation/"]
    print(f"MD_TOTAL {len(md_rel)}")
    print(f"ORPHAN_NOTES {len(orphan_notes)}")
    for item in orphan_notes[:200]:
        print(f"ORPHAN {item}")

    print(f"CANVAS_ISSUES {len(canvas_issues)}")
    for canvas_rel, item in canvas_issues[:200]:
        print(f"CANVAS {canvas_rel} => {item}")

    for legacy in legacy_paths:
        refs = []
        needle = f"[[{legacy}"
        for path in md_files:
            text = path.read_text(encoding="utf-8", errors="ignore")
            if needle in text or legacy in text:
                refs.append(path.relative_to(root).as_posix())
        unique_refs = sorted(set(refs))
        print(f"LEGACY_REF {legacy} {len(unique_refs)}")
        for ref in unique_refs[:60]:
            print(f"  {ref}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
