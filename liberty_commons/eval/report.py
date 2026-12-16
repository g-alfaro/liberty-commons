"""Render a score report as Markdown."""

from __future__ import annotations

from typing import Any


def _pct(value: float | None) -> str:
    return "n/a" if value is None else f"{value * 100:.1f}%"


def to_markdown(report: dict[str, Any], system_name: str = "system under test") -> str:
    s = report["summary"]
    lines = [
        f"# Evaluation report: {system_name}",
        "",
        f"Spec version: {report['spec_version']}",
        "",
        "## Summary",
        "",
        f"- Questions scored: {s['questions_scored']} "
        f"({s['answerable']} answerable, {s['unanswerable']} not answerable)",
        f"- Missing answers: {s['missing_answers']}; answers for unknown questions: "
        f"{s['unknown_answers']}",
        f"- Answers that pass the provenance schema: {s['schema_valid_answers']}",
        "",
        "## Citations (answerable questions)",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| Citation precision | {_pct(s['citation_precision'])} |",
        f"| Citation recall | {_pct(s['citation_recall'])} |",
        f"| All expected sources cited | {_pct(s['all_expected_sources_cited_rate'])} |",
        "",
        "## Abstention",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| Correct abstention (not answerable, abstained) "
        f"| {_pct(s['correct_abstention_rate'])} |",
        f"| Unwarranted answer (not answerable, answered) | {_pct(s['unwarranted_answer_rate'])} |",
        f"| Incorrect abstention (answerable, abstained) "
        f"| {_pct(s['incorrect_abstention_rate'])} |",
        "",
        "## Sentences",
        "",
        f"- Sentences: {s['sentences']}",
        f"- Sentences without evidence: {s['sentences_without_evidence']}",
        f"- Sentences with the wrong class: {s['wrong_class_sentences']} "
        f"(of {s['class_checks']} checkable)",
        "",
        "## Per question",
        "",
        "| Id | Jurisdiction | Answerable | Outcome | Expected sources cited |",
        "|---|---|---|---|---|",
    ]
    for row in report["per_question"]:
        lines.append(
            f"| {row['id']} | {row['jurisdiction']} | {'yes' if row['answerable'] else 'no'} "
            f"| {row['outcome']} | {'yes' if row['all_expected_cited'] else 'no'} |"
        )
    if report["missing_answer_ids"]:
        lines += ["", "Missing: " + ", ".join(report["missing_answer_ids"])]
    return "\n".join(lines) + "\n"
