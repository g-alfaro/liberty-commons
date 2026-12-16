"""The common document format that every connector produces."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

DOCUMENT_SCHEMA_VERSION = "0.2"
DOCUMENT_SCHEMA_PATH = (
    Path(__file__).resolve().parent.parent.parent / "connectors" / "document.schema.json"
)


@dataclass(frozen=True)
class OfficialDocument:
    """One official document, as published, with where and when it was fetched.

    ``heading`` and ``summary`` are copied from the source without interpretation. For most
    acts the heading is the issuing body; for laws it is the title. Mapping them to the
    ``source`` of a provenance evidence is left to the consumer.
    """

    source: str
    official_id: str
    document_type: str
    heading: str
    summary: str | None
    published_date: date
    url: str
    text: str
    retrieved_at: datetime
    ocr: bool = False

    @property
    def text_sha256(self) -> str:
        return hashlib.sha256(self.text.encode("utf-8")).hexdigest()

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["published_date"] = self.published_date.isoformat()
        data["retrieved_at"] = self.retrieved_at.isoformat()
        data["text_sha256"] = self.text_sha256
        data["document_schema_version"] = DOCUMENT_SCHEMA_VERSION
        return data

    def to_json_line(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, sort_keys=True)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> OfficialDocument:
        errors = validate_document_dict(data)
        if errors:
            raise ValueError("; ".join(errors))
        return cls(
            source=data["source"],
            official_id=data["official_id"],
            document_type=data["document_type"],
            heading=data["heading"],
            summary=data["summary"],
            published_date=date.fromisoformat(data["published_date"]),
            url=data["url"],
            text=data["text"],
            retrieved_at=datetime.fromisoformat(data["retrieved_at"]),
            ocr=data["ocr"],
        )


def validate_document_dict(data: dict[str, Any]) -> list[str]:
    """Return schema problems for a serialized document (empty list = valid)."""
    schema = json.loads(DOCUMENT_SCHEMA_PATH.read_text(encoding="utf-8"))
    errors = sorted(e.message for e in Draft202012Validator(schema).iter_errors(data))
    if not errors and data["text_sha256"] != hashlib.sha256(data["text"].encode()).hexdigest():
        errors.append("text_sha256 does not match text")
    return errors
