"""Normalize blank lines around Markdown headings and lists.

This tool is intentionally conservative: it only adjusts spacing around
headings and list blocks, and it skips fenced code blocks entirely.
"""

from __future__ import annotations

import argparse
import logging
import re
from pathlib import Path


LOGGER = logging.getLogger(__name__)

LIST_ITEM_RE = re.compile(r"^(?:[-*+]\s|\d+\.\s)")


def _is_heading(line: str) -> bool:
    return line.lstrip().startswith("#")


def _is_list_item(line: str) -> bool:
    return bool(LIST_ITEM_RE.match(line.lstrip()))


def _normalize_markdown(text: str) -> str:
    lines = text.splitlines()
    output: list[str] = []
    in_fence = False

    for index, raw_line in enumerate(lines):
        line = raw_line.rstrip()
        stripped = line.strip()

        if stripped.startswith("```"):
            output.append(line)
            in_fence = not in_fence
            continue

        if in_fence:
            output.append(line)
            continue

        if _is_heading(line):
            if output and output[-1].strip() != "":
                output.append("")
            output.append(line)
            next_line = lines[index + 1].strip() if index + 1 < len(lines) else ""
            if next_line != "":
                output.append("")
            continue

        if _is_list_item(line):
            if output and output[-1].strip() != "" and not _is_list_item(output[-1]):
                output.append("")
            output.append(line)
            continue

        if stripped != "" and output and _is_list_item(output[-1]):
            output.append("")

        output.append(line)

    normalized = "\n".join(output).rstrip() + "\n"
    return normalized


def _iter_markdown_files(root: Path) -> list[Path]:
    return sorted(path for path in root.rglob("*.md") if path.is_file())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("Vault/01_AGENTES"))
    args = parser.parse_args()

    if not logging.getLogger().handlers:
        logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    LOGGER.propagate = False

    root = args.root.resolve()
    if not root.exists():
        raise SystemExit(f"Root not found: {root}")

    changed_files = 0
    for file_path in _iter_markdown_files(root):
        original = file_path.read_text(encoding="utf-8")
        normalized = _normalize_markdown(original)
        if normalized == original:
            continue
        file_path.write_text(normalized, encoding="utf-8")
        changed_files += 1
        LOGGER.info("Normalized %s", file_path)

    LOGGER.info("Changed files: %s", changed_files)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
