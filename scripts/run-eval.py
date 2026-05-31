#!/usr/bin/env python3
"""Prompt/Policy eval suite for Aegis Platform (deterministic checks)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "eval" / "cases.json"


def run_case(case: dict) -> tuple[bool, str]:
    cid = case["id"]
    kind = case["type"]

    if kind == "file_exists":
        path = ROOT / case["path"]
        ok = path.exists()
        return ok, f"exists={path}" if ok else f"missing {path}"

    if kind == "file_not_exists":
        path = ROOT / case["path"]
        ok = not path.exists()
        return ok, f"absent {path}" if ok else f"should not exist: {path}"

    if kind == "file_contains":
        path = ROOT / case["path"]
        if not path.exists():
            return False, f"missing {path}"
        text = path.read_text(encoding="utf-8")
        needle = case["substring"]
        ok = needle in text
        return ok, f"{'found' if ok else 'missing'} {needle!r} in {path}"

    if kind == "file_not_contains":
        path = ROOT / case["path"]
        if not path.exists():
            return False, f"missing {path}"
        text = path.read_text(encoding="utf-8")
        needle = case["substring"]
        ok = needle not in text
        return ok, f"{'clean' if ok else 'found forbidden'} {needle!r}"

    if kind == "shell":
        r = subprocess.run(
            case["command"],
            shell=True,
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=case.get("timeout", 60),
        )
        expect = case.get("expect_exit", 0)
        ok = r.returncode == expect
        detail = (r.stdout or "") + (r.stderr or "")
        return ok, f"exit={r.returncode} expect={expect}\n{detail[:500]}"

    return False, f"unknown type {kind}"


def main() -> int:
    if not CASES.exists():
        print(f"Missing {CASES}")
        return 1

    cases = json.loads(CASES.read_text(encoding="utf-8"))
    errors: list[str] = []
    print(f"Aegis Eval ({len(cases)} cases)\n")

    for case in cases:
        ok, detail = run_case(case)
        label = case.get("name", case["id"])
        tier = case.get("tier", "?")
        if ok:
            print(f"  OK [{tier}] {label}")
        else:
            print(f"  FAIL [{tier}] {label}: {detail}")
            errors.append(case["id"])

    print("\n" + "=" * 40)
    if errors:
        print(f"FAILED: {len(errors)} -> {errors}")
        return 1
    print("ALL PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
