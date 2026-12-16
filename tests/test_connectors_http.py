from __future__ import annotations

from pathlib import Path

import pytest

from liberty_commons.connectors import (
    PoliteClient,
    Response,
    RobotsDisallowedError,
    TransportError,
)

UA = "liberty-commons-test/0.1 (+https://example.org/contact)"


class FakeSite:
    """Serves canned responses and records every request, in order."""

    def __init__(self, pages: dict[str, Response]) -> None:
        self.pages = pages
        self.requests: list[str] = []

    def __call__(self, url: str, user_agent: str) -> Response:
        self.requests.append(url)
        assert user_agent == UA
        return self.pages.get(url, Response(url=url, status=404, body=b""))


def ok(url: str, body: bytes = b"hello") -> Response:
    return Response(url=url, status=200, body=body)


def make(pages: dict[str, Response], **kw: object) -> tuple[PoliteClient, FakeSite, list[float]]:
    site = FakeSite(pages)
    sleeps: list[float] = []
    now = [0.0]

    def sleep(seconds: float) -> None:
        sleeps.append(seconds)
        now[0] += seconds

    client = PoliteClient(
        UA,
        transport=site,
        clock=lambda: now[0],
        sleep=sleep,
        **kw,  # type: ignore[arg-type]
    )
    return client, site, sleeps


def test_user_agent_must_have_contact() -> None:
    with pytest.raises(ValueError):
        PoliteClient("just-a-name/1.0")


def test_no_robots_file_means_allowed() -> None:
    client, site, _ = make({"https://a.test/x": ok("https://a.test/x")})
    assert client.get("https://a.test/x").body == b"hello"
    assert site.requests == ["https://a.test/robots.txt", "https://a.test/x"]


def test_disallowed_path_is_refused_and_never_requested() -> None:
    robots = Response(
        url="https://a.test/robots.txt", status=200, body=b"User-agent: *\nDisallow: /private/\n"
    )
    client, site, _ = make({"https://a.test/robots.txt": robots})
    with pytest.raises(RobotsDisallowedError):
        client.get("https://a.test/private/doc")
    assert "https://a.test/private/doc" not in site.requests
    assert client.allowed("https://a.test/public/doc")


def test_robots_forbidden_or_broken_means_do_not_fetch() -> None:
    for status in (401, 403, 500):
        robots = Response(url="https://a.test/robots.txt", status=status, body=b"")
        client, _, _ = make({"https://a.test/robots.txt": robots})
        with pytest.raises(RobotsDisallowedError):
            client.get("https://a.test/x")


def test_robots_is_read_once_per_host() -> None:
    client, site, _ = make(
        {"https://a.test/1": ok("https://a.test/1"), "https://a.test/2": ok("https://a.test/2")}
    )
    client.get("https://a.test/1")
    client.get("https://a.test/2")
    assert site.requests.count("https://a.test/robots.txt") == 1


def test_requests_to_one_host_are_spaced() -> None:
    client, _, sleeps = make(
        {"https://a.test/1": ok("https://a.test/1"), "https://a.test/2": ok("https://a.test/2")}
    )
    client.get("https://a.test/1")
    client.get("https://a.test/2")
    assert sleeps and all(s > 0 for s in sleeps)
    assert max(sleeps) <= 2.0


def test_different_hosts_do_not_wait_for_each_other() -> None:
    pages = {"https://a.test/1": ok("https://a.test/1"), "https://b.test/1": ok("https://b.test/1")}
    client, _, sleeps = make(pages, min_interval=2.0)
    client.get("https://a.test/1")
    client.get("https://b.test/1")
    # each host: robots.txt then the page; only the second request of a host may wait
    assert len(sleeps) == 2


def test_redirect_to_another_host_is_refused() -> None:
    page = Response(url="https://elsewhere.test/x", status=200, body=b"x")
    client, _, _ = make({"https://a.test/x": page})
    with pytest.raises(TransportError):
        client.get("https://a.test/x")


def test_http_error_raises() -> None:
    client, _, _ = make({})
    with pytest.raises(TransportError):
        client.get("https://a.test/missing")


def test_cache_avoids_second_download(tmp_path: Path) -> None:
    client, site, _ = make(
        {"https://a.test/x": ok("https://a.test/x", b"data")}, cache_dir=tmp_path
    )
    assert client.get("https://a.test/x").body == b"data"
    before = len(site.requests)
    assert client.get("https://a.test/x").body == b"data"
    assert len(site.requests) == before
