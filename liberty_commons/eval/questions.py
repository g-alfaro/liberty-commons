"""Load and validate question and answer JSONL files."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

QUESTION_SCHEMA_PATH = (
    Path(__file__).resolve().parent.parent.parent / "eval" / "question.schema.json"
)


class DatasetError(ValueError):
    """Raised when a JSONL file is malformed."""


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise DatasetError(f"{path}:{number}: invalid JSON: {exc}") from exc
        if not isinstance(row, dict):
            raise DatasetError(f"{path}:{number}: each line must be a JSON object")
        rows.append(row)
    return rows


def load_questions(path: Path) -> list[dict[str, Any]]:
    """Load questions, checking the schema and that ids are unique."""
    schema = json.loads(QUESTION_SCHEMA_PATH.read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)
    rows = _read_jsonl(path)
    seen: set[str] = set()
    for row in rows:
        errors = [e.message for e in validator.iter_errors(row)]
        if errors:
            raise DatasetError(f"{path}: question {row.get('id', '?')}: {'; '.join(errors)}")
        if row["id"] in seen:
            raise DatasetError(f"{path}: duplicate id {row['id']}")
        seen.add(row["id"])
    return rows


def load_answers(path: Path) -> dict[str, dict[str, Any]]:
    """Load answers keyed by ``question_id`` (one answer per line)."""
    answers: dict[str, dict[str, Any]] = {}
    for row in _read_jsonl(path):
        qid = row.get("question_id")
        if not isinstance(qid, str) or not qid:
            raise DatasetError(f"{path}: every answer needs a question_id")
        if qid in answers:
            raise DatasetError(f"{path}: more than one answer for {qid}")
        answers[qid] = row
    return answers
