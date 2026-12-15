"""Fail if the repo mentions private product internals or looks like it holds secrets."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", ".venv", ".mypy_cache", ".ruff_cache", ".pytest_cache", "__pycache__"}
SKIP_FILES = {"check_boundary.py", "LICENSE", "LICENSE-DATA"}
PATTERNS = {
    "private repo name": re.compile(r"liberty-(api|web|legislative|docs)\b", re.I),
    "cloud run host": re.compile(r"\.run\.app\b", re.I),
    "private key block": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "api key assignment": re.compile(
        r"(api[_-]?key|secret|token)\s*[:=]\s*['\"][A-Za-z0-9_\-]{16,}"
    ),
    "cloud project id": re.compile(r"liberty-\d{6}"),
}


def main() -> int:
    bad = 0
    for path in ROOT.rglob("*"):
        if not path.is_file() or SKIP_DIRS & set(path.parts) or path.name in SKIP_FILES:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for label, rx in PATTERNS.items():
            for m in rx.finditer(text):
                line = text.count("\n", 0, m.start()) + 1
                print(f"{path.relative_to(ROOT)}:{line}: {label}")
                bad += 1
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
