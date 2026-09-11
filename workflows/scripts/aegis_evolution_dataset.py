#!/usr/bin/env python3
"""Build an evolution dataset from completed task run records and raw traces.

Public prompts never copy raw trace lines. business_benefit is always false.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shlex
import sys
from datetime import date
from pathlib import Path
from typing import Any

SCHEMA_VERSION = 1
DONE_STATES = {"COMPLETED", "FAILED"}
KNOWN_SKILLS = [
    "dev-inbox",
    "dev-clarify",
    "dev-backfill",
    "git-commit",
    "wiki-maintain",
    "grilling",
    "graphify",
    "graphify-publish",
    "graph-navigate",
    "decompose-story",
    "differential-review",
    "dev-retro",
]


class DatasetError(ValueError):
    pass


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _field(text: str, label: str) -> str:
    match = re.search(r"\|\s*%s\s*\|\s*([^|\n]+)" % re.escape(label), text)
    return match.group(1).strip() if match else ""


def _bullet(text: str, label: str) -> str:
    match = re.search(r"^-\s*%s[：:]\s*(.*)$" % re.escape(label), text, re.M)
    return match.group(1).strip() if match else ""


def _split_names(raw: str) -> list[str]:
    parts = re.split(r"[,，、/]+", raw.strip())
    skip = {"", "无", "none", "-", "（无）", "(none)"}
    return [item.strip() for item in parts if item.strip() not in skip]


def _mentions(text: str) -> list[str]:
    found = [name for name in KNOWN_SKILLS if re.search(r"\b%s\b" % re.escape(name), text)]
    return found


def _trace_mentions(trace: Path) -> list[str]:
    found: set[str] = set()
    for line in trace.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(obj, dict):
            continue
        blob = " ".join(str(obj.get(key) or "") for key in ("event", "tool_name", "name"))
        found.update(_mentions(blob))
        payload = obj.get("payload")
        if isinstance(payload, dict):
            blob = " ".join(str(payload.get(key) or "") for key in ("tool_name", "name"))
            found.update(_mentions(blob))
    return [name for name in KNOWN_SKILLS if name in found]


def _iter_run_records(runs_dir: Path, include_archive: bool) -> list[Path]:
    records = sorted(path for path in runs_dir.glob("*.md") if path.is_file())
    archive = runs_dir / "archive"
    if include_archive and archive.is_dir():
        records.extend(sorted(path for path in archive.glob("*.md") if path.is_file()))
    return records


def _candidate(record: Path, runs_dir: Path) -> dict[str, Any] | None:
    text = record.read_text(encoding="utf-8")
    if "<!-- aegis:sample-fixture -->" in text:
        return None
    status = _field(text, "任务状态")
    if status not in DONE_STATES:
        return None
    task_id = _field(text, "任务编号") or record.stem
    if not task_id:
        return None
    trace = runs_dir / "raw" / task_id / "trace.jsonl"
    if not trace.is_file():
        return None
    matched = _split_names(_bullet(text, "匹配 Skill"))
    mentioned = _trace_mentions(trace)
    truth = matched or mentioned
    if not truth:
        return None
    what = _bullet(text, "WHAT")
    entry = _field(text, "入口")
    prompt = "\n".join(
        [
            "frozen task summary (task-derived). task_id=%s status=%s entry=%s."
            % (task_id, status, entry or "-"),
            "WHAT: %s" % (what or "(empty)"),
            "tools mentioned: %s." % ", ".join(mentioned or truth),
            "Extract only named skills.",
        ]
    )
    raw = trace.read_text(encoding="utf-8")
    if any(line.strip() and line.strip() in prompt for line in raw.splitlines()):
        raise DatasetError("prompt copied raw trace from %s" % task_id)
    return {
        "id": task_id,
        "family": (matched[0] if matched else mentioned[0]),
        "prompt": prompt,
        "ground_truth": ",".join(truth),
        "source_record": str(record),
        "trace_sha256": _sha256(raw),
    }


def _assign_splits(case_ids: list[str]) -> dict[str, str]:
    ordered = sorted(case_ids)
    if len(ordered) < 3:
        return {}
    assigned = {item: "train" for item in ordered[:-2]}
    assigned[ordered[-2]] = "validation"
    assigned[ordered[-1]] = "holdout"
    return assigned


def export_from_runs(
    runs_dir: Path,
    *,
    target: str,
    include_archive: bool = True,
    score_script: Path | None = None,
) -> dict[str, Any]:
    if not runs_dir.is_dir():
        raise DatasetError("runs dir missing: %s" % runs_dir)
    scorer = score_script or Path(__file__).resolve()
    eligible: list[dict[str, Any]] = []
    skipped = 0
    for record in _iter_run_records(runs_dir, include_archive):
        case = _candidate(record, runs_dir)
        if case is None:
            skipped += 1
            continue
        eligible.append(case)
    splits = _assign_splits([case["id"] for case in eligible])
    ready = bool(splits)
    cases: list[dict[str, Any]] = []
    if ready:
        for case in eligible:
            expected = case["ground_truth"]
            command = "%s %s score %s" % (
                shlex.quote(sys.executable),
                shlex.quote(str(scorer)),
                shlex.quote(expected),
            )
            cases.append(
                {
                    "id": case["id"],
                    "split": splits[case["id"]],
                    "family": case["family"],
                    "prompt": case["prompt"],
                    "ground_truth": expected,
                    "verify": {
                        "command": command,
                        "cwd": ".",
                        "critical_command": "test -f output.json",
                    },
                    "source_trace_sha256": case["trace_sha256"],
                }
            )
    version = "%s-%s" % (date.today().isoformat(), _sha256(",".join(case["id"] for case in cases))[:12])
    dataset = {
        "schema_version": SCHEMA_VERSION,
        "dataset_id": "task-derived-%s" % target,
        "dataset_version": version,
        "target": target,
        "sample_class": "task-derived",
        "business_benefit": False,
        "model": "offline-extractor-v1",
        "environment": "macos-sandbox",
        "budget": "no-model-call",
        "cases": cases,
    }
    return {
        "ready": ready,
        "reason": "" if ready else "need at least 3 completed tasks with traces and skill labels",
        "eligible": len(eligible),
        "skipped": skipped,
        "dataset": dataset,
        "business_benefit_claimed": False,
    }


def score_output(expected: str) -> int:
    names = [item for item in expected.split(",") if item]
    path = Path("output.json")
    if not path.is_file():
        print("missing output.json", file=sys.stderr)
        return 1
    payload = json.loads(path.read_text(encoding="utf-8"))
    actual = payload.get("skill_refs")
    if actual != names:
        print("expected %s got %s" % (names, actual), file=sys.stderr)
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export or score task-derived evolution datasets")
    sub = parser.add_subparsers(dest="cmd", required=True)
    export = sub.add_parser("export-from-runs")
    export.add_argument("--runs-dir", required=True)
    export.add_argument("--target", default="wiki-maintain")
    export.add_argument("--output", required=True)
    export.add_argument("--report")
    export.add_argument("--include-archive", action="store_true", default=True)
    export.add_argument("--no-archive", action="store_true")
    score = sub.add_parser("score")
    score.add_argument("expected")
    args = parser.parse_args(argv)
    if args.cmd == "score":
        return score_output(args.expected)
    output = Path(args.output)
    if output.exists():
        print("output exists: %s" % output, file=sys.stderr)
        return 2
    try:
        result = export_from_runs(
            Path(args.runs_dir),
            target=args.target,
            include_archive=not args.no_archive,
        )
    except DatasetError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result["dataset"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.report:
        report_path = Path(args.report)
        if report_path.exists():
            print("report exists: %s" % report_path, file=sys.stderr)
            return 2
        payload = {key: value for key, value in result.items() if key != "dataset"}
        payload["dataset_path"] = str(output)
        report_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if not result["ready"]:
        print(result["reason"], file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
