"""Two toy systems for demonstrating the harness.

These are NOT a reference for how to build a good answering system.
"""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from typing import Any

SPEC_VERSION = "0.1"
PLACEHOLDER_SOURCE = {"body": "none", "url": "https://example.org/nothing-consulted"}
_STOPWORDS_TEXT = (
    "de la el los las un una unos unas y o en a al del por para con que se su sus es son cual "
    "cuales como cuanto cuantos cuantas cuando donde quien segun hay puede pueden ser lo le"
)
STOPWORDS = frozenset(_STOPWORDS_TEXT.split())


def _tokens(text: str) -> set[str]:
    plain = unicodedata.normalize("NFKD", text.casefold())
    plain = "".join(c for c in plain if not unicodedata.combining(c))
    return {t for t in re.findall(r"[a-z0-9]+", plain) if len(t) > 2 and t not in STOPWORDS}


def always_abstain(questions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """A system that never answers."""
    return [
        {
            "spec_version": SPEC_VERSION,
            "question_id": q["id"],
            "abstained": True,
            "abstention": {
                "reason": "This example system always abstains.",
                "sources_consulted": [PLACEHOLDER_SOURCE],
            },
        }
        for q in questions
    ]


def load_corpus(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def keyword_search(
    questions: list[dict[str, Any]], corpus: list[dict[str, Any]], min_overlap: int = 3
) -> list[dict[str, Any]]:
    """Answer with the corpus fragment sharing the most words with the question.

    Abstains when no fragment shares at least ``min_overlap`` words.
    """
    consulted = sorted({f["url"] for f in corpus})
    answers: list[dict[str, Any]] = []
    for q in questions:
        q_tokens = _tokens(q["question"])
        best: dict[str, Any] | None = None
        best_score = 0
        for fragment in corpus:
            overlap = len(q_tokens & _tokens(fragment["quoted_fragment"]))
            if overlap > best_score:
                best, best_score = fragment, overlap
        if best is None or best_score < min_overlap:
            answers.append(
                {
                    "spec_version": SPEC_VERSION,
                    "question_id": q["id"],
                    "abstained": True,
                    "abstention": {
                        "reason": "No fragment matched the question words closely enough.",
                        "sources_consulted": [
                            {"body": "example corpus", "url": url} for url in consulted
                        ],
                    },
                }
            )
            continue
        answers.append(
            {
                "spec_version": SPEC_VERSION,
                "question_id": q["id"],
                "abstained": False,
                "sentences": [
                    {
                        "text": best["quoted_fragment"],
                        "provenance_class": best["provenance_class"],
                        "class_declared_by": "source",
                        "evidence": [
                            {
                                "source": {
                                    "body": best["body"],
                                    "document_type": best["document_type"],
                                    "official_id": best["official_id"],
                                },
                                "url": best["url"],
                                "published_date": best["published_date"],
                                "quoted_fragment": best["quoted_fragment"],
                                "data_cutoff_date": best["data_cutoff_date"],
                            }
                        ],
                    }
                ],
            }
        )
    return answers
