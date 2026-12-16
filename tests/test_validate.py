from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from liberty_commons.validate import validate_answer, validate_file

EXAMPLES = Path(__file__).resolve().parent.parent / "spec" / "examples"
VALID = sorted((EXAMPLES / "valid").glob("*.json"))
INVALID = sorted((EXAMPLES / "invalid").glob("*.json"))


def test_examples_exist() -> None:
    assert VALID and INVALID


@pytest.mark.parametrize("path", VALID, ids=lambda p: p.name)
def test_valid_examples_pass(path: Path) -> None:
    result = validate_file(path)
    assert result.ok, result.errors


@pytest.mark.parametrize("path", INVALID, ids=lambda p: p.name)
def test_invalid_examples_fail(path: Path) -> None:
    assert not validate_file(path).ok


def _valid() -> dict[str, object]:
    return copy.deepcopy(
        json.loads((EXAMPLES / "valid" / "answer_official_record.json").read_text())
    )


def test_non_object_rejected() -> None:
    assert not validate_answer([]).ok


def test_extra_field_rejected() -> None:
    answer = _valid()
    answer["confidence"] = 0.9
    assert not validate_answer(answer).ok


def test_class_cannot_be_omitted_even_if_evidence_is_present() -> None:
    answer = _valid()
    del answer["sentences"][0]["provenance_class"]  # type: ignore[index]
    assert not validate_answer(answer).ok


def test_official_record_cannot_be_declared_by_system() -> None:
    answer = _valid()
    answer["sentences"][0]["class_declared_by"] = "system"  # type: ignore[index]
    assert not validate_answer(answer).ok


def test_wrong_spec_version_rejected() -> None:
    answer = _valid()
    answer["spec_version"] = "9.9"
    assert not validate_answer(answer).ok


def test_blank_fragment_rejected_by_semantic_rule() -> None:
    answer = _valid()
    answer["sentences"][0]["evidence"][0]["quoted_fragment"] = "   "  # type: ignore[index]
    result = validate_answer(answer)
    assert not result.ok and any("blank" in e for e in result.errors)


def test_one_of_failure_has_a_short_readable_message() -> None:
    result = validate_answer(
        {
            "spec_version": "0.1",
            "abstained": True,
            "abstention": {
                "reason": "x",
                "sources_consulted": [{"body": "b", "url": "https://e.org/"}],
            },
            "sentences": [],
        }
    )
    assert result.errors and all(len(e) < 200 for e in result.errors)
