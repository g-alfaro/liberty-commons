from __future__ import annotations

import json
from datetime import UTC, date, datetime
from pathlib import Path

import pytest

from liberty_commons.connectors import OfficialDocument, PoliteClient, Response
from liberty_commons.connectors.bora import (
    LISTING_URL,
    ParseError,
    UnsupportedSectionError,
    ensure_primera,
    fetch_current_edition,
    parse_detail,
    parse_listing,
)
from liberty_commons.connectors.document import validate_document_dict

FIX = Path(__file__).resolve().parent.parent / "connectors" / "fixtures" / "bora"
UA = "liberty-commons-test/0.1 (+https://example.org/contact)"
BASE = "https://www.boletinoficial.gob.ar"
NOW = datetime(2026, 12, 16, 12, 0, tzinfo=UTC)
# The real robots.txt of the site, as read on 2026-12-16.
ROBOTS = (
    b"User-agent: *\nDisallow: /detalleAviso/segunda/*\n"
    b"Disallow: /seccion/segunda/*\nDisallow: /seccion/segunda\n"
)


def read(name: str) -> str:
    return (FIX / name).read_text(encoding="utf-8")


def test_listing_finds_each_notice_once_with_its_official_id() -> None:
    items = parse_listing(read("listing_primera.html"))
    assert [i.aviso_id for i in items] == ["351883", "351884", "351885", "351886"]
    law = items[0]
    assert law.official_id == "Ley 27829"
    assert law.published_date == date(2026, 12, 16)
    assert law.url == f"{BASE}/detalleAviso/primera/351883/20261216"
    resolution = items[2]
    assert resolution.heading == "INSTITUTO NACIONAL DE TECNOLOGÍA AGROPECUARIA"
    assert resolution.official_id == "Resolución 398/2026"


def test_detail_of_a_law() -> None:
    url = f"{BASE}/detalleAviso/primera/351883/20261216"
    doc = parse_detail(read("detail_ley_27829.html"), url, NOW)
    assert doc.official_id == "Ley 27829"
    assert doc.document_type == "Ley"
    assert doc.heading.startswith("FORTALECIMIENTO, SOSTENIBILIDAD")
    assert doc.summary == "Disposiciones."
    assert doc.published_date == date(2026, 12, 16)
    assert "sancionan con fuerza de Ley" in doc.text
    assert "<p>" not in doc.text and "  " not in doc.text
    assert "{" not in doc.text  # no stylesheet text


def test_detail_of_a_resolution() -> None:
    url = f"{BASE}/detalleAviso/primera/351885/20261216"
    doc = parse_detail(read("detail_resolucion_398_2026.html"), url, NOW)
    assert (doc.document_type, doc.official_id) == ("Resolución", "Resolución 398/2026")
    assert doc.heading == "INSTITUTO NACIONAL DE TECNOLOGÍA AGROPECUARIA"
    assert doc.summary == "RESOL-2026-398-APN-CD#INTA"
    assert doc.text.startswith("Ciudad de Buenos Aires, 24/11/2026")


def test_page_without_the_expected_structure_is_an_error() -> None:
    with pytest.raises(ParseError):
        parse_detail(
            "<html><body>nothing here</body></html>", f"{BASE}/detalleAviso/primera/1/20261216", NOW
        )


def test_second_section_is_refused_before_any_request() -> None:
    with pytest.raises(UnsupportedSectionError):
        ensure_primera(f"{BASE}/seccion/segunda")
    with pytest.raises(UnsupportedSectionError):
        ensure_primera(f"{BASE}/detalleAviso/segunda/1/20261216")
    with pytest.raises(UnsupportedSectionError):
        parse_detail("<html></html>", f"{BASE}/detalleAviso/segunda/1/20261216", NOW)


def test_serialization_round_trip_and_schema() -> None:
    url = f"{BASE}/detalleAviso/primera/351885/20261216"
    doc = parse_detail(read("detail_resolucion_398_2026.html"), url, NOW)
    data = json.loads(doc.to_json_line())
    assert validate_document_dict(data) == []
    assert OfficialDocument.from_dict(data) == doc


def test_tampered_text_fails_the_hash_check() -> None:
    url = f"{BASE}/detalleAviso/primera/351885/20261216"
    data = json.loads(
        parse_detail(read("detail_resolucion_398_2026.html"), url, NOW).to_json_line()
    )
    data["text"] += " tampered"
    assert any("sha256" in e for e in validate_document_dict(data))


def site() -> dict[str, Response]:
    pages = {f"{BASE}/robots.txt": Response(url=f"{BASE}/robots.txt", status=200, body=ROBOTS)}
    listing = Response(url=LISTING_URL, status=200, body=read("listing_primera.html").encode())
    pages[LISTING_URL] = listing
    for aviso, fixture in [
        ("351883", "detail_ley_27829.html"),
        ("351885", "detail_resolucion_398_2026.html"),
    ]:
        url = f"{BASE}/detalleAviso/primera/{aviso}/20261216"
        pages[url] = Response(url=url, status=200, body=read(fixture).encode())
    for aviso in ("351884", "351886"):
        url = f"{BASE}/detalleAviso/primera/{aviso}/20261216"
        pages[url] = Response(url=url, status=200, body=b"<html>broken</html>")
    return pages


def client_for(pages: dict[str, Response], requests: list[str]) -> PoliteClient:
    def transport(url: str, user_agent: str) -> Response:
        requests.append(url)
        return pages.get(url, Response(url=url, status=404, body=b""))

    return PoliteClient(UA, transport=transport, min_interval=0, sleep=lambda _: None)


def test_fetch_edition_reports_pages_it_could_not_read() -> None:
    requests: list[str] = []
    result = fetch_current_edition(client_for(site(), requests), now=lambda: NOW)
    assert [d.official_id for d in result.documents] == ["Ley 27829", "Resolución 398/2026"]
    assert [u.rsplit("/", 2)[-2] for u, _ in result.skipped] == ["351884", "351886"]
    assert not any("segunda" in r for r in requests)


def test_fetch_limit_caps_the_requests() -> None:
    requests: list[str] = []
    result = fetch_current_edition(client_for(site(), requests), limit=1, now=lambda: NOW)
    assert len(result.documents) == 1
    assert sum("detalleAviso" in r for r in requests) == 1
