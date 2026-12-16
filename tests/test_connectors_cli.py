from __future__ import annotations

import argparse
import json
from pathlib import Path

import pytest

from liberty_commons import cli
from liberty_commons.connectors import PoliteClient, Response
from liberty_commons.connectors.document import validate_document_dict

from .test_connectors_bora import BASE, LISTING_URL, UA, site


def test_cli_writes_validated_jsonl_and_reports_skips(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    pages = site()

    def transport(url: str, user_agent: str) -> Response:
        return pages.get(url, Response(url=url, status=404, body=b""))

    monkeypatch.setattr(
        cli,
        "build_client",
        lambda args: PoliteClient(UA, transport=transport, min_interval=0, sleep=lambda _: None),
    )
    out = tmp_path / "bora.jsonl"
    assert cli.main(["connectors", "bora", "--out", str(out)]) == 0
    rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines()]
    assert [r["official_id"] for r in rows] == ["Ley 27829", "Resolución 398/2026"]
    assert all(validate_document_dict(r) == [] for r in rows)
    assert all(r["url"].startswith(f"{BASE}/detalleAviso/primera/") for r in rows)
    assert "2 documents, 2 skipped" in capsys.readouterr().err


def test_default_user_agent_names_the_project_and_a_contact() -> None:
    assert "liberty-commons" in cli.DEFAULT_USER_AGENT and "https://" in cli.DEFAULT_USER_AGENT


def test_build_client_rejects_an_anonymous_user_agent() -> None:
    args = argparse.Namespace(user_agent="anonymous", min_interval=2.0, cache_dir=None)
    with pytest.raises(ValueError):
        cli.build_client(args)


def test_listing_url_is_the_first_section() -> None:
    assert LISTING_URL.endswith("/seccion/primera")


def test_cli_reports_transport_failure_without_a_traceback(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def transport(url: str, user_agent: str) -> Response:
        raise cli.TransportError(f"{url}: connection reset")

    monkeypatch.setattr(
        cli,
        "build_client",
        lambda args: PoliteClient(UA, transport=transport, min_interval=0, sleep=lambda _: None),
    )
    assert cli.main(["connectors", "bora"]) == 1
    assert "error:" in capsys.readouterr().err
