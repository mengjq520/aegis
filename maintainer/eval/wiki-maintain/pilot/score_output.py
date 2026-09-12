#!/usr/bin/env python3
"""Compare workspace output.json to expected skill_refs. Exit 0 on match."""

from __future__ import annotations

import json
import sys
from pathlib import Path


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: score_output.py 'name1,name2'", file=sys.stderr)
        return 2
    expected = [item for item in sys.argv[1].split(",") if item]
    path = Path("output.json")
    if not path.is_file():
        print("missing output.json", file=sys.stderr)
        return 1
    payload = json.loads(path.read_text(encoding="utf-8"))
    actual = payload.get("skill_refs")
    if actual != expected:
        print("expected %s got %s" % (expected, actual), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
