#!/usr/bin/env python3
"""Validate experience-wiki lifecycle fields on fixtures or exported pages."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path
from typing import Any


REQUIRED = (
    "id",
    "source",
    "applicability",
    "related_capability",
    "evidence",
    "status",
    "expiry",
)
USABLE_STATUS = {"active"}


class LifecycleError(ValueError):
    pass


def _parse_frontmatter(text: str) -> dict[str, str]:
    if not text.startswith("---"):
        raise LifecycleError("missing YAML frontmatter")
    lines = text.splitlines()
    end = None
    for index, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            end = index
            break
    if end is None:
        raise LifecycleError("unterminated YAML frontmatter")
    fields: dict[str, str] = {}
    for line in lines[1:end]:
        if not line.strip() or ":" not in line:
            continue
        key, value = line.split(":", 1)
        fields[key.strip()] = value.strip()
    return fields


def load_entry(path: Path) -> dict[str, str]:
    fields = _parse_frontmatter(path.read_text(encoding="utf-8"))
    missing = [key for key in REQUIRED if not fields.get(key)]
    if missing:
        raise LifecycleError("missing fields %s in %s" % (",".join(missing), path))
    return fields


def evaluate_entry(entry: dict[str, str], today: date) -> dict[str, Any]:
    expiry = date.fromisoformat(entry["expiry"])
    expired = expiry < today
    usable = entry["status"] in USABLE_STATUS and not expired
    warning = not usable
    return {
        "id": entry["id"],
        "status": entry["status"],
        "expired": expired,
        "usable": usable,
        "warning": warning,
    }


def check_evidence_retention(
    report: Path,
    evidence_root: Path,
    today: date,
    retain_until: date,
) -> dict[str, Any]:
    payload = json.loads(report.read_text(encoding="utf-8"))
    relative = payload.get("evidence")
    if not relative:
        raise LifecycleError("report has no evidence path")
    target = evidence_root / str(relative)
    if today <= retain_until and not target.is_file():
        raise LifecycleError("evidence missing inside retention window: %s" % target)
    return {"ok": target.is_file(), "path": str(target)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate wiki lifecycle fixtures")
    parser.add_argument("--page", action="append", required=True)
    parser.add_argument("--today", default=date.today().isoformat())
    parser.add_argument("--output", required=True)
    args = parser.parse_args(argv)
    today = date.fromisoformat(args.today)
    rows = []
    try:
        for path in args.page:
            rows.append(evaluate_entry(load_entry(Path(path)), today))
    except LifecycleError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    output = Path(args.output)
    if output.exists():
        print("output exists: %s" % output, file=sys.stderr)
        return 2
    output.write_text(
        json.dumps(
            {
                "pages": rows,
                "usable": [row["id"] for row in rows if row["usable"]],
                "blocked": [row["id"] for row in rows if not row["usable"]],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
