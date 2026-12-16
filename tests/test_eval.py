from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from liberty_commons.cli import main
from liberty_commons.eval import load_answers, load_questions, score
from liberty_commons.eval.metrics import normalize_url
from liberty_commons.eval.questions import DatasetError
from liberty_commons.examples.systems import always_abstain, keyword_search, load_corpus

ROOT = Path(__file__).resolve().parent.parent
SEED = ROOT / "eval" / "questions.seed.jsonl"
CORPUS = ROOT / "eval" / "corpus" / "fragments.jsonl"
URL_A = "https://example.org/a"
URL_B = "https://example.org/b"


def question(qid: str, answerable: bool, sources: list[str], **extra: Any) -> dict[str, Any]:
    return {
        "id": qid,
        "jurisdiction": "AR-national",
        "question": "¿Pregunta de prueba?",
        "answerable": answerable,
        "expected_sources": sources,
        "notes": "",
        **extra,
    }


def evidence(url: str) -> dict[str, Any]:
    return {
        "source": {"body": "Body", "document_type": "Law", "official_id": "X-1"},
        "url": url,
        "published_date": "2025-01-01",
        "quoted_fragment": "texto",
        "data_cutoff_date": "2025-02-01",
    }


def answer(qid: str, urls: list[str], cls: str = "official_record") -> dict[str, Any]:
    by = "system" if cls == "ai_inference" else "source"
    return {
        "spec_version": "0.1",
        "question_id": qid,
        "abstained": False,
        "sentences": [
            {
                "text": "Frase.",
                "provenance_class": cls,
                "class_declared_by": by,
                "evidence": [evidence(u) for u in urls],
            }
        ],
    }


def abstention(qid: str) -> dict[str, Any]:
    return {
        "spec_version": "0.1",
        "question_id": qid,
        "abstained": True,
        "abstention": {
            "reason": "no data",
            "sources_consulted": [{"body": "b", "url": URL_A}],
        },
    }


# ---- seed dataset ----------------------------------------------------------------------


def test_seed_has_forty_questions_and_enough_unanswerable() -> None:
    questions = load_questions(SEED)
    assert len(questions) == 40
    assert sum(1 for q in questions if not q["answerable"]) >= 15


def test_seed_covers_three_jurisdiction_levels() -> None:
    jurisdictions = {q["jurisdiction"] for q in load_questions(SEED)}
    assert {"AR-national", "AR-RN", "AR-RN-Bariloche"} <= jurisdictions


def test_every_seed_source_was_opened_and_has_a_check() -> None:
    verification = json.loads((ROOT / "eval" / "verification.json").read_text(encoding="utf-8"))
    opened = set(verification["sources"])
    for q in load_questions(SEED):
        assert set(q["expected_sources"]) <= opened, q["id"]
        checks = verification["checks"][q["id"]]
        assert checks, q["id"]
        key = "must_contain" if q["answerable"] else "must_not_contain"
        assert all(key in c for c in checks), q["id"]
        assert {c["url"] for c in checks} == set(q["expected_sources"]), q["id"]


def test_expected_provenance_only_names_expected_sources() -> None:
    for q in load_questions(SEED):
        assert set(q.get("expected_provenance", {})) <= set(q["expected_sources"]), q["id"]


def test_unanswerable_questions_have_a_reason_in_notes() -> None:
    for q in load_questions(SEED):
        if not q["answerable"]:
            assert len(q["notes"]) > 20, q["id"]


def test_duplicate_ids_rejected(tmp_path: Path) -> None:
    line = json.dumps(question("q001", True, [URL_A]))
    path = tmp_path / "q.jsonl"
    path.write_text(f"{line}\n{line}\n", encoding="utf-8")
    with pytest.raises(DatasetError):
        load_questions(path)


def test_bad_question_rejected(tmp_path: Path) -> None:
    bad = question("q001", True, [URL_A])
    del bad["notes"]
    path = tmp_path / "q.jsonl"
    path.write_text(json.dumps(bad) + "\n", encoding="utf-8")
    with pytest.raises(DatasetError):
        load_questions(path)


# ---- metrics ---------------------------------------------------------------------------


def test_normalize_url() -> None:
    assert normalize_url("HTTPS://Example.org/a/#frag") == normalize_url("https://example.org/a")


def test_perfect_system() -> None:
    qs = [question("q001", True, [URL_A]), question("q002", False, [URL_B])]
    report = score(qs, {"q001": answer("q001", [URL_A]), "q002": abstention("q002")})
    s = report["summary"]
    assert s["citation_precision"] == 1.0
    assert s["citation_recall"] == 1.0
    assert s["correct_abstention_rate"] == 1.0
    assert s["unwarranted_answer_rate"] == 0.0
    assert s["incorrect_abstention_rate"] == 0.0


def test_wrong_source_lowers_precision_and_recall() -> None:
    qs = [question("q001", True, [URL_A])]
    s = score(qs, {"q001": answer("q001", [URL_B])})["summary"]
    assert s["citation_precision"] == 0.0
    assert s["citation_recall"] == 0.0


def test_extra_citation_lowers_precision_only() -> None:
    qs = [question("q001", True, [URL_A])]
    s = score(qs, {"q001": answer("q001", [URL_A, URL_B])})["summary"]
    assert s["citation_precision"] == 0.5
    assert s["citation_recall"] == 1.0


def test_abstaining_on_answerable_is_incorrect_and_zero_recall() -> None:
    qs = [question("q001", True, [URL_A])]
    s = score(qs, {"q001": abstention("q001")})["summary"]
    assert s["incorrect_abstention_rate"] == 1.0
    assert s["citation_recall"] == 0.0


def test_answering_unanswerable_is_unwarranted() -> None:
    qs = [question("q001", False, [URL_A])]
    s = score(qs, {"q001": answer("q001", [URL_A])})["summary"]
    assert s["unwarranted_answer_rate"] == 1.0
    assert s["correct_abstention_rate"] == 0.0


def test_sentence_without_evidence_is_counted() -> None:
    qs = [question("q001", True, [URL_A])]
    bad = answer("q001", [URL_A])
    bad["sentences"].append({"text": "Sin fuente.", "provenance_class": "official_record"})
    report = score(qs, {"q001": bad})
    assert report["summary"]["sentences_without_evidence"] == 1
    assert report["summary"]["schema_valid_answers"] == 0


def test_wrong_class_is_counted() -> None:
    qs = [question("q001", True, [URL_A], expected_provenance={URL_A: "official_record"})]
    ok = score(qs, {"q001": answer("q001", [URL_A])})["summary"]
    wrong = score(qs, {"q001": answer("q001", [URL_A], cls="ai_inference")})["summary"]
    assert (ok["class_checks"], ok["wrong_class_sentences"]) == (1, 0)
    assert (wrong["class_checks"], wrong["wrong_class_sentences"]) == (1, 1)


def test_missing_and_unknown_answers_are_reported() -> None:
    qs = [question("q001", True, [URL_A]), question("q002", True, [URL_A])]
    report = score(qs, {"q001": answer("q001", [URL_A]), "zzz": answer("zzz", [URL_A])})
    assert report["missing_answer_ids"] == ["q002"]
    assert report["unknown_answer_ids"] == ["zzz"]
    assert report["summary"]["questions_scored"] == 1


# ---- example systems -------------------------------------------------------------------


def test_always_abstain_never_answers() -> None:
    qs = load_questions(SEED)
    s = score(qs, {a["question_id"]: a for a in always_abstain(qs)})["summary"]
    assert s["correct_abstention_rate"] == 1.0
    assert s["incorrect_abstention_rate"] == 1.0
    assert s["schema_valid_answers"] == 40


def test_keyword_system_answers_the_session_convocation() -> None:
    qs = load_questions(SEED)
    answers = {a["question_id"]: a for a in keyword_search(qs, load_corpus(CORPUS))}
    target = next(q for q in qs if "Decreto 1147/26" in q["question"])
    assert answers[target["id"]]["abstained"] is False
    report = score(qs, answers)
    row = next(r for r in report["per_question"] if r["id"] == target["id"])
    assert row["all_expected_cited"] is True
    assert report["summary"]["schema_valid_answers"] == 40


def test_keyword_system_is_not_perfect() -> None:
    qs = load_questions(SEED)
    s = score(qs, {a["question_id"]: a for a in keyword_search(qs, load_corpus(CORPUS))})["summary"]
    assert s["citation_recall"] is not None and s["citation_recall"] < 0.5


# ---- command line ----------------------------------------------------------------------


def test_cli_end_to_end(tmp_path: Path) -> None:
    answers_path = tmp_path / "a.jsonl"
    assert main(["example", "abstain", "--questions", str(SEED), "--out", str(answers_path)]) == 0
    assert len(load_answers(answers_path)) == 40
    out_json, out_md = tmp_path / "r.json", tmp_path / "r.md"
    code = main(
        [
            "eval",
            "--questions",
            str(SEED),
            "--answers",
            str(answers_path),
            "--out-json",
            str(out_json),
            "--out-md",
            str(out_md),
        ]
    )
    assert code == 0
    assert json.loads(out_json.read_text(encoding="utf-8"))["summary"]["questions_scored"] == 40
    assert "Abstention" in out_md.read_text(encoding="utf-8")
