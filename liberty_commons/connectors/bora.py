"""Boletín Oficial de la República Argentina, primera sección.

Only the first section is supported. The site's robots.txt asks automated clients to stay
away from the second section, and this connector refuses those URLs even before asking.
Reads the current edition only: it does not guess archive addresses.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime
from html.parser import HTMLParser

from liberty_commons.connectors.document import OfficialDocument
from liberty_commons.connectors.htmltext import clean_text
from liberty_commons.connectors.http import PoliteClient

SOURCE_ID = "bora-primera"
BASE_URL = "https://www.boletinoficial.gob.ar"
LISTING_URL = f"{BASE_URL}/seccion/primera"
DETAIL_PREFIX = f"{BASE_URL}/detalleAviso/primera/"
_DETAIL_PATH = re.compile(r"^/detalleAviso/primera/(\d+)/(\d{8})$")
_TYPE_BEFORE_NUMBER = re.compile(r"^(.*?)\s+\d")
BLOCK_TAGS = frozenset({"p", "div", "br", "li", "tr", "table", "h1", "h2", "h3", "h4", "h5", "h6"})


class UnsupportedSectionError(ValueError):
    """The URL is not in the first section of the Boletín Oficial."""


class ParseError(ValueError):
    """The page does not have the structure this connector expects."""


@dataclass(frozen=True)
class ListingItem:
    url: str
    aviso_id: str
    published_date: date
    heading: str
    official_id: str


def ensure_primera(url: str) -> None:
    if not (url == LISTING_URL or url.startswith(DETAIL_PREFIX)):
        raise UnsupportedSectionError(f"only the first section is supported: {url}")


class _ListingParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.items: list[ListingItem] = []
        self._href: str | None = None
        self._cls: str | None = None
        self._item: list[str] = []
        self._smalls: list[str] = []
        self._buf: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        if tag == "a":
            href = a.get("href") or ""
            self._href = href if _DETAIL_PATH.match(href) else None
            self._item, self._smalls = [], []
        elif self._href and tag == "p" and "item" in (a.get("class") or "").split():
            self._buf = self._item
        elif self._href and tag == "small":
            self._smalls.append("")
            self._buf = None
            self._cls = "small"

    def handle_endtag(self, tag: str) -> None:
        if tag == "p":
            self._buf = None
        elif tag == "small":
            self._cls = None
        elif tag == "a" and self._href:
            self._finish()
            self._href = None

    def handle_data(self, data: str) -> None:
        if self._href is None:
            return
        if self._cls == "small" and self._smalls:
            self._smalls[-1] += data
        elif self._buf is not None:
            self._buf.append(data)

    def _finish(self) -> None:
        match = _DETAIL_PATH.match(self._href or "")
        smalls = [clean_text(s) for s in self._smalls if clean_text(s)]
        heading = clean_text(" ".join(self._item))
        if not (match and heading and smalls):
            return
        raw = match.group(2)
        self.items.append(
            ListingItem(
                url=f"{BASE_URL}{self._href}",
                aviso_id=match.group(1),
                published_date=date(int(raw[:4]), int(raw[4:6]), int(raw[6:])),
                heading=heading,
                official_id=smalls[0],
            )
        )


def parse_listing(html: str) -> list[ListingItem]:
    """Items of the first section, in page order, without duplicates."""
    parser = _ListingParser()
    parser.feed(html)
    seen: set[str] = set()
    items = []
    for item in parser.items:
        if item.url not in seen:
            seen.add(item.url)
            items.append(item)
    return items


class _DetailParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.heads: dict[str, str] = {}
        self._in_title = 0
        self._tag: str | None = None
        self._body_depth = 0
        self._skip = 0
        self.body_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        if tag in ("script", "style"):
            self._skip += 1
            return
        if self._body_depth:
            if tag == "div":
                self._body_depth += 1
            if tag in BLOCK_TAGS:
                self.body_parts.append("\n")
            return
        if tag == "div" and a.get("id") == "tituloDetalleAviso":
            self._in_title = 1
        elif tag == "div" and a.get("id") == "cuerpoDetalleAviso":
            self._body_depth = 1
        elif self._in_title and tag in ("h1", "h2", "h6"):
            self._tag = tag
        elif self._in_title and tag == "div":
            self._in_title += 1

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style"):
            self._skip = max(0, self._skip - 1)
            return
        if self._body_depth:
            if tag in BLOCK_TAGS:
                self.body_parts.append("\n")
            if tag == "div":
                self._body_depth -= 1
            return
        if tag == self._tag:
            self._tag = None
        elif tag == "div" and self._in_title:
            self._in_title -= 1

    def handle_data(self, data: str) -> None:
        if self._skip:
            return
        if self._body_depth:
            self.body_parts.append(data)
        elif self._tag:
            self.heads[self._tag] = (self.heads.get(self._tag, "") + data).strip()


def parse_detail(
    html: str, url: str, retrieved_at: datetime, ocr: bool = False
) -> OfficialDocument:
    """Normalize one detail page. Raises :class:`ParseError` if the structure is not there."""
    ensure_primera(url)
    match = _DETAIL_PATH.match(url.removeprefix(BASE_URL))
    if not match:
        raise ParseError(f"not a detail address: {url}")
    parser = _DetailParser()
    parser.feed(html)
    heading = clean_text(parser.heads.get("h1", ""))
    official_id = clean_text(parser.heads.get("h2", ""))
    text = clean_text("".join(parser.body_parts))
    if not (heading and official_id and text):
        raise ParseError(f"heading, official id or body missing in {url}")
    raw = match.group(2)
    type_match = _TYPE_BEFORE_NUMBER.match(official_id)
    return OfficialDocument(
        source=SOURCE_ID,
        official_id=official_id,
        document_type=type_match.group(1) if type_match else official_id,
        heading=heading,
        summary=clean_text(parser.heads.get("h6", "")) or None,
        published_date=date(int(raw[:4]), int(raw[4:6]), int(raw[6:])),
        url=url,
        text=text,
        retrieved_at=retrieved_at,
        ocr=ocr,
    )


@dataclass(frozen=True)
class FetchResult:
    documents: list[OfficialDocument]
    skipped: list[tuple[str, str]]  # (url, reason): pages that did not parse


def fetch_current_edition(
    client: PoliteClient,
    limit: int | None = None,
    now: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> FetchResult:
    """Download the documents of the current first-section edition.

    ``limit`` caps how many documents are fetched. A page that does not parse is reported in
    ``skipped`` with the reason; nothing is guessed to fill the gap.
    """
    listing = parse_listing(client.get(LISTING_URL).body.decode("utf-8", "replace"))
    documents: list[OfficialDocument] = []
    skipped: list[tuple[str, str]] = []
    for item in listing[:limit] if limit is not None else listing:
        ensure_primera(item.url)
        html = client.get(item.url).body.decode("utf-8", "replace")
        try:
            documents.append(parse_detail(html, item.url, now()))
        except ParseError as exc:
            skipped.append((item.url, str(exc)))
    return FetchResult(documents=documents, skipped=skipped)
