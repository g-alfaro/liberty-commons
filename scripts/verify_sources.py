"""Re-check the evaluation set against the live official sources.

For every question, each ``must_contain`` text has to appear in the source and each
``must_not_contain`` text has to be absent. Corpus fragments must appear verbatim.
Needs network access and, for PDFs, the ``pdftotext`` tool (poppler).

    python scripts/verify_sources.py

Politeness: a clear User-Agent, robots.txt respected, one request per source and a pause
between requests.
"""

from __future__ import annotations

import html
import json
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

ROOT = Path(__file__).resolve().parent.parent
USER_AGENT = "liberty-commons-verifier/0.1 (+https://github.com/g-alfaro/liberty-commons)"
PAUSE_SECONDS = 2.0


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).casefold()


def allowed_by_robots(url: str) -> bool:
    """Read robots.txt with our own User-Agent. 404 means no rules; 401/403 means closed."""
    parts = urlsplit(url)
    robots_url = f"{parts.scheme}://{parts.netloc}/robots.txt"
    try:
        body = fetch(robots_url).decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        return exc.code not in (401, 403)
    except OSError:
        return True
    parser = RobotFileParser()
    parser.parse(body.splitlines())
    return parser.can_fetch(USER_AGENT, url)


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=60) as response:
        return bytes(response.read())


def to_text(raw: bytes, kind: str, encoding: str) -> str:
    if kind == "pdf":
        with tempfile.TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "doc.pdf"
            pdf.write_bytes(raw)
            out = subprocess.run(
                ["pdftotext", "-layout", str(pdf), "-"], capture_output=True, check=True
            )
            return out.stdout.decode("utf-8", "replace")
    text = raw.decode(encoding, "replace")
    text = re.sub(r"(?s)<(script|style).*?</\1>", " ", text)
    return html.unescape(re.sub(r"<[^>]+>", " ", text))


def main() -> int:
    verification = json.loads((ROOT / "eval" / "verification.json").read_text(encoding="utf-8"))
    fragments = [
        json.loads(line)
        for line in (ROOT / "eval" / "corpus" / "fragments.jsonl").read_text("utf-8").splitlines()
        if line
    ]
    texts: dict[str, str] = {}
    failures = 0
    for url, meta in verification["sources"].items():
        if not allowed_by_robots(url):
            # Not a failure: robots.txt asks automated clients to stay away, so the
            # script does not fetch these sources (see eval/sources.md).
            print(f"MANUAL {url} (robots.txt disallows automated access)")
            continue
        try:
            texts[url] = norm(to_text(fetch(url), meta["kind"], meta["encoding"]))
            print(f"OPEN  {url} ({len(texts[url])} chars)")
        except (urllib.error.URLError, OSError, subprocess.CalledProcessError) as exc:
            print(f"FAIL  {url}: {exc}")
            failures += 1
        time.sleep(PAUSE_SECONDS)

    for qid, checks in verification["checks"].items():
        for check in checks:
            text = texts.get(check["url"])
            if text is None:
                continue
            if "must_contain" in check:
                ok = norm(check["must_contain"]) in text
                label = "contains"
                needle = check["must_contain"]
            else:
                ok = norm(check["must_not_contain"]) not in text
                label = "lacks"
                needle = check["must_not_contain"]
            if not ok:
                failures += 1
                print(f"FAIL  {qid}: source no longer {label} {needle!r}")
    for fragment in fragments:
        text = texts.get(fragment["url"])
        if text is not None and norm(fragment["quoted_fragment"]) not in text:
            failures += 1
            print(f"FAIL  corpus fragment not found: {fragment['official_id']}")

    print(f"{'OK' if not failures else 'PROBLEMS'}: {failures} failure(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
