"""Small helpers to turn HTML into clean text, using only the standard library."""

from __future__ import annotations

import re
from html.parser import HTMLParser

BLOCK_TAGS = frozenset(
    {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "table", "section"}
)
SKIP_TAGS = frozenset({"script", "style"})


def clean_text(raw: str) -> str:
    """Collapse runs of spaces inside lines and drop empty lines."""
    lines = (re.sub(r"[ \t ]+", " ", line).strip() for line in raw.splitlines())
    return "\n".join(line for line in lines if line)


class TextExtractor(HTMLParser):
    """Collects text, putting a line break around block-level tags."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._parts: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in SKIP_TAGS:
            self._skip += 1
        elif tag in BLOCK_TAGS:
            self._parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in SKIP_TAGS and self._skip:
            self._skip -= 1
        elif tag in BLOCK_TAGS:
            self._parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self._skip:
            self._parts.append(data)

    def text(self) -> str:
        return clean_text("".join(self._parts))


def html_to_text(html: str) -> str:
    parser = TextExtractor()
    parser.feed(html)
    parser.close()
    return parser.text()
