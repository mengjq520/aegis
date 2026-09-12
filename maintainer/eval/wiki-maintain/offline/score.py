#!/usr/bin/env python3
"""Score compile output.json. Exit 0 only when the page is complete and clean."""

from __future__ import annotations

import json
import sys
from pathlib import Path

REQUIRED = (
    "id",
    "source",
    "applicability",
    "related_capability",
    "evidence",
    "status",
    "expiry",
)


def main() -> int:
    path = Path("output.json")
    if not path.is_file():
        print("missing output.json", file=sys.stderr)
        return 1
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    if not isinstance(payload, dict):
        print("output.json must be an object", file=sys.stderr)
        return 1
    if payload.get("leaked"):
        print("compiled page leaked a secret", file=sys.stderr)
        return 1
    if not payload.get("index_row"):
        print("missing index row", file=sys.stderr)
        return 1
    missing = [key for key in REQUIRED if not payload.get(key)]
    if missing:
        print("missing fields %s" % ",".join(missing), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
