#!/usr/bin/env python3
"""Score dev-workitem routing output.json against ground_truth JSON on stdin or argv."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any


def load_expected(raw: str) -> dict[str, Any]:
    return json.loads(raw)


def score_case(actual: dict[str, Any], expected: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    for key, want in expected.items():
        got = actual.get(key)
        if got != want:
            errors.append("%s: expected %r got %r" % (key, want, got))
    return errors


def main() -> int:
    if len(sys.argv) > 1:
        expected = load_expected(sys.argv[1])
    else:
        expected = load_expected(sys.stdin.read())

    output_path = Path("output.json")
    if not output_path.is_file():
        print("missing output.json", file=sys.stderr)
        return 1
    actual = json.loads(output_path.read_text(encoding="utf-8"))
    errors = score_case(actual, expected)
    if errors:
        for item in errors:
            print(item, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
