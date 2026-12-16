"""Validate answers against the provenance spec (JSON Schema + semantic rules)."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date
from importlib import resources
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

SCHEMA_PATH = Path(__file__).resolve().parent.parent / "spec" / "provenance.schema.json"


@dataclass(frozen=True)
class ValidationResult:
    """Outcome of validating one answer."""

    errors: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def load_schema() -> dict[str, Any]:
    """Load the schema from the repo checkout or from package data."""
    if SCHEMA_PATH.exists():
        return dict(json.loads(SCHEMA_PATH.read_text(encoding="utf-8")))
    data = resources.files("liberty_commons").joinpath("provenance.schema.json")
    return dict(json.loads(data.read_text(encoding="utf-8")))


def _parse_date(value: Any) -> date | None:
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        return None


def _semantic_errors(answer: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    for i, sentence in enumerate(answer.get("sentences", [])):
        for j, ev in enumerate(sentence.get("evidence", [])):
            where = f"sentences[{i}].evidence[{j}]"
            published = _parse_date(ev.get("published_date"))
            cutoff = _parse_date(ev.get("data_cutoff_date"))
            if published is None:
                errors.append(f"{where}: published_date is not a real calendar date")
            if cutoff is None:
                errors.append(f"{where}: data_cutoff_date is not a real calendar date")
            if published and cutoff and cutoff < published:
                errors.append(f"{where}: data_cutoff_date is earlier than published_date")
            if not str(ev.get("quoted_fragment", "")).strip():
                errors.append(f"{where}: quoted_fragment is blank")
    return errors


def _readable(error: Any) -> str:
    """Short message; the default oneOf message dumps the whole document."""
    if error.validator == "oneOf" and not error.absolute_path:
        return (
            "must be either an answer (sentences, no abstention) "
            "or an abstention (abstention, no sentences), not both and not neither"
        )
    return str(error.message)


def validate_answer(answer: Any) -> ValidationResult:
    """Return every problem found in ``answer``; an empty list means it is valid."""
    if not isinstance(answer, dict):
        return ValidationResult(["answer must be a JSON object"])
    validator = Draft202012Validator(load_schema())
    errors = sorted(
        f"{'/'.join(str(p) for p in e.absolute_path) or '<root>'}: {_readable(e)}"
        for e in validator.iter_errors(answer)
    )
    if not errors:
        errors.extend(_semantic_errors(answer))
    return ValidationResult(errors)


def validate_file(path: Path) -> ValidationResult:
    """Validate a JSON file."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return ValidationResult([f"cannot read {path}: {exc}"])
    return validate_answer(data)
