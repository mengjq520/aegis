#!/usr/bin/env python3
"""Experience-wiki helpers: snapshot wiki-maintain output and validate lifecycle fields.

This is not a second compiler. Pattern pages are written only by wiki-maintain.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import date
from pathlib import Path
from typing import Any


class CompileError(ValueError):
    pass


class LifecycleError(ValueError):
    pass


SKIP_NAMES = {"_template.md"}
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


def _pattern_ids(wiki_dir: Path) -> list[str]:
    patterns = wiki_dir / "patterns"
    if not patterns.is_dir():
        return []
    return sorted(
        path.stem
        for path in patterns.glob("*.md")
        if path.name not in SKIP_NAMES
    )


def compile_wiki(source_wiki: Path, wiki_dir: Path) -> dict[str, Any]:
    if not source_wiki.is_dir():
        raise CompileError("maintained wiki missing: %s" % source_wiki)
    if wiki_dir.resolve() != source_wiki.resolve():
        if wiki_dir.exists():
            shutil.rmtree(wiki_dir)
        shutil.copytree(source_wiki, wiki_dir, dirs_exist_ok=False)
    patterns = _pattern_ids(wiki_dir)
    index = wiki_dir / "index.md"
    if not index.is_file():
        index.write_text("# Experience Wiki Index\n", encoding="utf-8")
    return {
        "wiki_dir": str(wiki_dir),
        "source_wiki": str(source_wiki),
        "created": [],
        "updated": [],
        "patterns": patterns,
        "suggest_add_capability": bool(any(item.startswith("fail-") for item in patterns)),
        "target": "",
        "entry": "wiki-maintain",
    }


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


def _cmd_snapshot(args: argparse.Namespace) -> int:
    try:
        report = compile_wiki(Path(args.source_wiki), Path(args.wiki_dir))
    except CompileError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


def _cmd_validate(args: argparse.Namespace) -> int:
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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Snapshot or validate experience wiki")
    sub = parser.add_subparsers(dest="cmd", required=True)
    snap = sub.add_parser("snapshot", help="Copy wiki-maintain output into an evolution work dir")
    snap.add_argument("--source-wiki", required=True)
    snap.add_argument("--wiki-dir", required=True)
    snap.add_argument("--output")
    snap.set_defaults(func=_cmd_snapshot)
    val = sub.add_parser("validate", help="Validate wiki lifecycle fixtures")
    val.add_argument("--page", action="append", required=True)
    val.add_argument("--today", default=date.today().isoformat())
    val.add_argument("--output", required=True)
    val.set_defaults(func=_cmd_validate)
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
