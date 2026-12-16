"""Command line entry point."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from liberty_commons.eval import load_answers, load_questions, score, to_markdown
from liberty_commons.examples.systems import always_abstain, keyword_search, load_corpus
from liberty_commons.validate import validate_file


def _cmd_validate(args: argparse.Namespace) -> int:
    failed = 0
    for path in args.files:
        result = validate_file(path)
        if result.ok:
            print(f"OK    {path}")
        else:
            failed += 1
            print(f"FAIL  {path}")
            for err in result.errors:
                print(f"      {err}")
    return 1 if failed else 0


def _cmd_eval(args: argparse.Namespace) -> int:
    questions = load_questions(args.questions)
    answers = load_answers(args.answers)
    report = score(questions, answers)
    if args.out_json:
        args.out_json.write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    markdown = to_markdown(report, args.name)
    if args.out_md:
        args.out_md.write_text(markdown, encoding="utf-8")
    else:
        print(markdown)
    return 0


def _cmd_example(args: argparse.Namespace) -> int:
    questions = load_questions(args.questions)
    if args.system == "abstain":
        answers = always_abstain(questions)
    else:
        if args.corpus is None:
            print("the keyword system needs --corpus", file=sys.stderr)
            return 2
        answers = keyword_search(questions, load_corpus(args.corpus))
    text = "".join(json.dumps(a, ensure_ascii=False) + "\n" for a in answers)
    if args.out:
        args.out.write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="liberty-commons")
    sub = parser.add_subparsers(dest="command", required=True)

    val = sub.add_parser("validate", help="validate answer JSON files against the spec")
    val.add_argument("files", nargs="+", type=Path)
    val.set_defaults(func=_cmd_validate)

    ev = sub.add_parser("eval", help="score an answers JSONL file against a questions file")
    ev.add_argument("--questions", type=Path, required=True)
    ev.add_argument("--answers", type=Path, required=True)
    ev.add_argument("--name", default="system under test")
    ev.add_argument("--out-json", type=Path)
    ev.add_argument("--out-md", type=Path)
    ev.set_defaults(func=_cmd_eval)

    ex = sub.add_parser("example", help="run a toy example system to produce answers")
    ex.add_argument("system", choices=["abstain", "keyword"])
    ex.add_argument("--questions", type=Path, required=True)
    ex.add_argument("--corpus", type=Path)
    ex.add_argument("--out", type=Path)
    ex.set_defaults(func=_cmd_example)

    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
