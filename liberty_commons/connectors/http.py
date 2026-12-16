"""A polite HTTP client: identified, robots.txt-aware, rate-limited and cacheable."""

from __future__ import annotations

import hashlib
import re
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

DEFAULT_MIN_INTERVAL = 2.0
MAX_BYTES = 20 * 1024 * 1024


class RobotsDisallowedError(Exception):
    """robots.txt does not allow this client to fetch the URL."""


class TransportError(Exception):
    """The network request failed."""


@dataclass(frozen=True)
class Response:
    url: str
    status: int
    body: bytes
    headers: dict[str, str] = field(default_factory=dict)


Transport = Callable[[str, str], Response]


def urllib_transport(url: str, user_agent: str) -> Response:
    """Fetch ``url`` with urllib. HTTP error codes are returned, not raised."""
    request = urllib.request.Request(url, headers={"User-Agent": user_agent})
    try:
        with urllib.request.urlopen(request, timeout=60) as resp:
            body = resp.read(MAX_BYTES + 1)
            status, final_url, headers = resp.status, resp.geturl(), dict(resp.headers)
    except urllib.error.HTTPError as exc:
        return Response(url=url, status=exc.code, body=b"", headers=dict(exc.headers or {}))
    except OSError as exc:
        raise TransportError(f"{url}: {exc}") from exc
    if len(body) > MAX_BYTES:
        raise TransportError(f"{url}: response larger than {MAX_BYTES} bytes")
    return Response(url=final_url, status=status, body=body, headers=headers)


def _host(url: str) -> str:
    return urlsplit(url).netloc.lower()


class PoliteClient:
    """GET client for connectors.

    - ``user_agent`` must say who is asking: it needs a contact URL or email.
    - robots.txt is read once per host, with the same User-Agent. 404 and 410 mean no rules;
      any other failure to read it is treated as "do not fetch".
    - At least ``min_interval`` seconds pass between two requests to the same host.
    - Redirects to another host are refused.
    - With ``cache_dir`` set, a URL is downloaded once and then read from disk.
    """

    def __init__(
        self,
        user_agent: str,
        min_interval: float = DEFAULT_MIN_INTERVAL,
        transport: Transport = urllib_transport,
        cache_dir: Path | None = None,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        if not re.search(r"(https?://|@)", user_agent):
            raise ValueError("user_agent must include a contact URL or email address")
        self.user_agent = user_agent
        self.min_interval = min_interval
        self._transport = transport
        self._cache_dir = cache_dir
        self._clock = clock
        self._sleep = sleep
        self._robots: dict[str, RobotFileParser] = {}
        self._last_request: dict[str, float] = {}

    def _throttled(self, url: str) -> Response:
        host = _host(url)
        last = self._last_request.get(host)
        if last is not None:
            wait = self.min_interval - (self._clock() - last)
            if wait > 0:
                self._sleep(wait)
        try:
            return self._transport(url, self.user_agent)
        finally:
            self._last_request[host] = self._clock()

    def _robots_for(self, url: str) -> RobotFileParser:
        parts = urlsplit(url)
        host = parts.netloc.lower()
        if host in self._robots:
            return self._robots[host]
        parser = RobotFileParser()
        response = self._throttled(f"{parts.scheme}://{parts.netloc}/robots.txt")
        if response.status in (404, 410):
            parser.parse([])
        elif response.status == 200:
            parser.parse(response.body.decode("utf-8", "replace").splitlines())
        else:
            parser.parse(["User-agent: *", "Disallow: /"])
        self._robots[host] = parser
        return parser

    def allowed(self, url: str) -> bool:
        return self._robots_for(url).can_fetch(self.user_agent, url)

    def get(self, url: str) -> Response:
        """Fetch ``url`` politely. Raises on robots refusal, transport failure or HTTP errors."""
        cache_file = self._cache_path(url)
        if cache_file is not None and cache_file.exists():
            return Response(url=url, status=200, body=cache_file.read_bytes())
        if not self.allowed(url):
            raise RobotsDisallowedError(f"robots.txt does not allow fetching {url}")
        response = self._throttled(url)
        if _host(response.url) != _host(url):
            raise TransportError(f"{url}: redirected to another host ({response.url})")
        if response.status != 200:
            raise TransportError(f"{url}: HTTP {response.status}")
        if cache_file is not None:
            cache_file.parent.mkdir(parents=True, exist_ok=True)
            cache_file.write_bytes(response.body)
        return response

    def _cache_path(self, url: str) -> Path | None:
        if self._cache_dir is None:
            return None
        return self._cache_dir / hashlib.sha256(url.encode("utf-8")).hexdigest()
