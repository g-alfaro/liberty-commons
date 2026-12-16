# Connectors

> **Minimal reference example.** This directory shows one way to build a corpus for the
> evaluation set from public official sources. It is intentionally small and **not a roadmap**: no
> further connectors are planned. The core of this repository is the provenance spec (`spec/`) and
> the evaluation set (`eval/`).

Small, polite readers for **public official sources**. They produce one common document format
(`connectors/document.schema.json`, JSON Lines). They do not search, rank or answer anything:
that is product territory and stays out of this repository (see `docs/SCOPE.md`).

## What is here (0.2)

| Source | Id | Scope |
|---|---|---|
| Boletín Oficial de la República Argentina | `bora-primera` | First section only, current edition only |

```bash
liberty-commons connectors bora --limit 5 --out bora.jsonl
```

Options: `--cache-dir` (keep downloaded pages), `--user-agent` (must include a contact URL or
email), `--min-interval` (seconds between requests to a host, default 2).

## Politeness rules (enforced in `http.py`)

- Reads `robots.txt` once per host with its own User-Agent. 404/410 means no rules; any other
  failure (401, 403, 5xx) is treated as "disallow all".
- Spacing between requests to the same host; refuses cross-host redirects; 20 MiB cap.
- Anonymous User-Agents are rejected.

## Deliberately not included

- **BORA second section** (`robots.txt` disallows it).
- **Boletín Oficial de Río Negro**: its `robots.txt` disallows `/download/`, where the PDFs live. A
  connector would need written permission from the publisher.
- **Digesto de Bariloche**: it is a single-page app over an undocumented internal API and we found
  no terms of use. Out of scope for this repository.

## Document format

Each line has `source`, `official_id`, `document_type`, `heading`, `summary`, `published_date`
(the edition date), `url`, `text`, `text_sha256`, `retrieved_at`, `ocr`. The connector does not decide
what is an evidence source: it only copies what the source declares.

## Scanned PDFs (optional)

`pdf.py` reads the text layer with `pdftotext` (poppler). If the layer is thin and OCR is allowed, it
falls back to OCR, which needs `pip install "liberty-commons[ocr]"` plus the Tesseract and poppler
system packages. Documents extracted that way carry `ocr: true`. The OCR path is covered by unit
tests with injected functions; it has **not** been exercised end to end against a real scan.

## Tests

Parsers run against abridged real excerpts in `connectors/fixtures/` (no network). One live check
against BORA was run by hand on 2026-12-16 (2 documents, 0 skipped).
