"""Command line entry point."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from liberty_commons.validate import validate_file


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="liberty-commons")
    sub = parser.add_subparsers(dest="command", required=True)
    val = sub.add_parser("validate", help="validate answer JSON files against the spec")
    val.add_argument("files", nargs="+", type=Path)
    args = parser.parse_args(argv)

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


if __name__ == "__main__":
    sys.exit(main())
