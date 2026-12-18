"""Validate or freeze a versioned charset snapshot; no model imports."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from heraldpica_charset import Charset, CharsetError, load_charset, write_charset


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    validate = sub.add_parser("validate")
    validate.add_argument("path")
    freeze = sub.add_parser("freeze")
    freeze.add_argument("path")
    freeze.add_argument("--output", required=True)
    freeze.add_argument("--id", required=True)
    freeze.add_argument("--source-note", default="")
    args = parser.parse_args(argv)
    try:
        charset = load_charset(args.path)
        if args.command == "freeze":
            charset = Charset(
                characters=charset.characters,
                id=args.id,
                relations=charset.relations,
                source={"note": args.source_note} if args.source_note else {},
            )
            write_charset(charset, args.output)
        print(json.dumps(charset.identity(), ensure_ascii=False))
        return 0
    except CharsetError as error:
        print(json.dumps({"error": str(error)}, ensure_ascii=False), file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
