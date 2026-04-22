"""Detect and repair mojibake in Obsidian vault markdown files."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

try:
    from ftfy import fix_text
except ImportError as exc:  # pragma: no cover - handled at runtime
    raise SystemExit(
        "ftfy is required. Install with: .venv\\Scripts\\python.exe -m pip install ftfy"
    ) from exc


MOJIBAKE_RE = re.compile(
    r"(Ã¡|Ã¢|Ã£|Ã¤|Ã§|Ã©|Ãª|Ã­|Ã³|Ã´|Ãµ|Ãº|ÃÁ|ÃÉ|ÃÍ|ÃÓ|ÃÔ|ÃÕ|ÃÚ|ÃÇ|ÃŠ|Ã‰|Ã“|Ãš|Ã‘|Â·|Âº|Âª|â€”|â€“|â€˜|â€™|â€œ|â€�|ðŸ|�|\u0081|\u009d|\u009c|\u0093|\u0094)"
)

TEXT_EXTENSIONS = (".md", ".htm", ".html")


@dataclass(slots=True)
class FileResult:
    path: str
    changed: bool
    markers_before: int
    markers_after: int


def iter_text_files(root: Path) -> Iterable[Path]:
    """Yield text documents to repair, excluding generated plugin state."""
    for extension in TEXT_EXTENSIONS:
        for path in root.rglob(f"*{extension}"):
            if any(part.startswith(".") for part in path.parts):
                continue
            yield path


def count_markers(text: str) -> int:
    """Return the number of mojibake-like markers in text."""
    return len(MOJIBAKE_RE.findall(text))


def repair_text(text: str) -> str:
    """Repair common mojibake while preserving valid Unicode."""
    normalized = text.lstrip("\ufeff")
    return fix_text(normalized, normalization="NFC")


def analyze_file(path: Path) -> tuple[FileResult, str | None]:
    """Analyze one file and return a result plus repaired content when improved."""
    original = path.read_text(encoding="utf-8", errors="strict")
    repaired = repair_text(original)
    before = count_markers(original)
    after = count_markers(repaired)
    changed = repaired != original and after <= before
    result = FileResult(
        path=str(path.as_posix()),
        changed=changed,
        markers_before=before,
        markers_after=after if changed else before,
    )
    return result, repaired if changed else None


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default="Vault", help="Vault root to scan.")
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Write repaired content back to files.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        help="Limit the number of changed files in the report. 0 means no limit.",
    )
    return parser


def main() -> int:
    """Run the vault encoding inspection or repair."""
    parser = build_parser()
    args = parser.parse_args()

    root = Path(args.root)
    if not root.exists() and root.name == "vault":
        fallback_root = root.with_name("Vault")
        if fallback_root.exists():
            root = fallback_root

    if not root.exists():
        raise SystemExit(f"Root not found: {root}")

    results: list[FileResult] = []
    changed_count = 0
    scanned_count = 0

    for path in iter_text_files(root):
        scanned_count += 1
        result, repaired = analyze_file(path)
        if result.changed:
            changed_count += 1
            if args.apply and repaired is not None:
                path.write_text(repaired, encoding="utf-8", newline="\n")
        results.append(result)

    changed_results = [result for result in results if result.changed]
    if args.limit > 0:
        changed_results = changed_results[: args.limit]

    payload = {
        "root": str(root.as_posix()),
        "scanned_files": scanned_count,
        "changed_files": changed_count,
        "results": [asdict(result) for result in changed_results],
    }
    json.dump(payload, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())