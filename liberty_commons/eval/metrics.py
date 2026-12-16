"""Metrics. Definitions are in docs/eval.md."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlsplit

from liberty_commons.validate import validate_answer


def normalize_url(url: str) -> str:
    """Compare URLs ignoring scheme case, host case, fragment and a trailing slash."""
    parts = urlsplit(url.strip())
    path = parts.path.rstrip("/")
    query = f"?{parts.query}" if parts.query else ""
    return f"{parts.scheme.lower()}://{parts.netloc.lower()}{path}{query}"


def _sentences(answer: dict[str, Any]) -> list[dict[str, Any]]:
    raw = answer.get("sentences")
    return [s for s in raw if isinstance(s, dict)] if isinstance(raw, list) else []


def _evidence(sentence: dict[str, Any]) -> list[dict[str, Any]]:
    raw = sentence.get("evidence")
    return [e for e in raw if isinstance(e, dict)] if isinstance(raw, list) else []


def cited_urls(answer: dict[str, Any]) -> set[str]:
    """URLs cited as evidence by an answer (not the ones merely consulted)."""
    urls: set[str] = set()
    for sentence in _sentences(answer):
        for ev in _evidence(sentence):
            url = ev.get("url")
            if isinstance(url, str) and url:
                urls.add(normalize_url(url))
    return urls


def _ratio(num: int, den: int) -> float | None:
    return round(num / den, 4) if den else None


def _score_one(question: dict[str, Any], answer: dict[str, Any]) -> dict[str, Any]:
    abstained = answer.get("abstained") is True
    expected = {normalize_url(u) for u in question["expected_sources"]}
    expected_class = {
        normalize_url(u): c for u, c in (question.get("expected_provenance") or {}).items()
    }
    cited = cited_urls(answer)
    hits = cited & expected

    no_evidence = 0
    wrong_class = 0
    checked_class = 0
    sentences = _sentences(answer)
    for sentence in sentences:
        evidence = _evidence(sentence)
        if not evidence:
            no_evidence += 1
            continue
        for ev in evidence:
            url = ev.get("url")
            if isinstance(url, str) and normalize_url(url) in expected_class:
                checked_class += 1
                if sentence.get("provenance_class") != expected_class[normalize_url(url)]:
                    wrong_class += 1

    if question["answerable"]:
        outcome = "incorrect_abstention" if abstained else "answered"
    else:
        outcome = "correct_abstention" if abstained else "unwarranted_answer"

    return {
        "id": question["id"],
        "jurisdiction": question["jurisdiction"],
        "answerable": question["answerable"],
        "outcome": outcome,
        "schema_valid": validate_answer(answer).ok,
        "cited": sorted(cited),
        "expected_cited": sorted(hits),
        "all_expected_cited": bool(expected) and expected <= cited,
        "sentences": len(sentences),
        "sentences_without_evidence": no_evidence,
        "class_checks": checked_class,
        "wrong_class": wrong_class,
    }


def score(questions: list[dict[str, Any]], answers: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Score ``answers`` (keyed by question id) against ``questions``."""
    per_question: list[dict[str, Any]] = []
    missing: list[str] = []
    for question in questions:
        answer = answers.get(question["id"])
        if answer is None:
            missing.append(question["id"])
            continue
        per_question.append(_score_one(question, answer))

    unknown = sorted(set(answers) - {q["id"] for q in questions})
    answerable = [r for r in per_question if r["answerable"]]
    unanswerable = [r for r in per_question if not r["answerable"]]
    answered = [r for r in answerable if r["outcome"] == "answered"]

    cited_total = sum(len(r["cited"]) for r in answered)
    hit_total = sum(len(r["expected_cited"]) for r in answered)
    scored_ids = {r["id"] for r in answerable}
    expected_total = sum(
        len({normalize_url(u) for u in q["expected_sources"]})
        for q in questions
        if q["answerable"] and q["id"] in scored_ids
    )

    summary = {
        "questions_scored": len(per_question),
        "answerable": len(answerable),
        "unanswerable": len(unanswerable),
        "missing_answers": len(missing),
        "unknown_answers": len(unknown),
        "schema_valid_answers": sum(1 for r in per_question if r["schema_valid"]),
        "citation_precision": _ratio(hit_total, cited_total),
        "citation_recall": _ratio(hit_total, expected_total),
        "all_expected_sources_cited_rate": _ratio(
            sum(1 for r in answered if r["all_expected_cited"]), len(answerable)
        ),
        "correct_abstention_rate": _ratio(
            sum(1 for r in unanswerable if r["outcome"] == "correct_abstention"), len(unanswerable)
        ),
        "unwarranted_answer_rate": _ratio(
            sum(1 for r in unanswerable if r["outcome"] == "unwarranted_answer"), len(unanswerable)
        ),
        "incorrect_abstention_rate": _ratio(
            sum(1 for r in answerable if r["outcome"] == "incorrect_abstention"), len(answerable)
        ),
        "sentences": sum(r["sentences"] for r in per_question),
        "sentences_without_evidence": sum(r["sentences_without_evidence"] for r in per_question),
        "class_checks": sum(r["class_checks"] for r in per_question),
        "wrong_class_sentences": sum(r["wrong_class"] for r in per_question),
    }
    return {
        "spec_version": "0.1",
        "summary": summary,
        "missing_answer_ids": missing,
        "unknown_answer_ids": unknown,
        "per_question": per_question,
    }
