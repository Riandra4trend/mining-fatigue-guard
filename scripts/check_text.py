"""Repository text rules from ``AGENTS.md``, checked on every text file.

* No em dash (U+2014) and no en dash (U+2013) anywhere: code, comments, docs, copy, tests, fixtures
* A Markdown list item does not end with a full stop (an ellipsis is fine), outside fenced code blocks

Run with ``uv run python scripts/check_text.py`` (part of ``npm run lint``). Prints one line per finding and exits
with 1 when there is any.
"""

from __future__ import annotations

import re
import sys
from collections.abc import Iterator
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN = {chr(0x2014): "em dash", chr(0x2013): "en dash"}
SKIP_DIRS = frozenset(
    {
        ".git",
        ".venv",
        "node_modules",
        "dist",
        ".mypy_cache",
        ".ruff_cache",
        ".pytest_cache",
        "__pycache__",
        "data",
        "models",
        "test-results",
        "playwright-report",
    }
)
SKIP_FILES = frozenset({"uv.lock", "package-lock.json"})
TEXT_SUFFIXES = frozenset(
    {".py", ".ts", ".tsx", ".css", ".json", ".md", ".toml", ".html", ".svg", ".yml", ".yaml", ".txt", ".conf"}
)
TEXT_NAMES = frozenset({"Makefile", "Dockerfile", ".gitignore", ".gitattributes", ".dockerignore", ".env.example"})
LIST_ITEM = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+\S")
FENCE = "```"
ELLIPSIS = "..."


def text_files(root: Path) -> Iterator[Path]:
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if any(part in SKIP_DIRS for part in relative.parts) or path.name in SKIP_FILES or not path.is_file():
            continue
        if path.suffix in TEXT_SUFFIXES or path.name in TEXT_NAMES:
            yield path


def dash_findings(path: Path, lines: list[str]) -> Iterator[str]:
    for number, line in enumerate(lines, start=1):
        for character, name in FORBIDDEN.items():
            if character in line:
                yield f"{path}:{number}: {name}"


def list_findings(path: Path, lines: list[str]) -> Iterator[str]:
    fenced = False
    for number, line in enumerate(lines, start=1):
        if line.lstrip().startswith(FENCE):
            fenced = not fenced
            continue
        stripped = line.rstrip()
        if not fenced and LIST_ITEM.match(stripped) and stripped.endswith(".") and not stripped.endswith(ELLIPSIS):
            yield f"{path}:{number}: list item ends with a full stop"


def main() -> int:
    findings: list[str] = []
    for path in text_files(ROOT):
        lines = path.read_text(encoding="utf-8").splitlines()
        relative = path.relative_to(ROOT)
        findings += dash_findings(relative, lines)
        if path.suffix == ".md":
            findings += list_findings(relative, lines)
    for finding in findings:
        print(finding)
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
