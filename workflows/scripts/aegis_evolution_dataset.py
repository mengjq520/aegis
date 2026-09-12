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
    "git-commit",
    "wiki-maintain",
    "grilling",
    "graphify",
    "graphify-publish",
    "graph-navigate",
    "decompose-story",
    "dev-workitem",
    "differential-review",
    "security-review",
]
SKILL_ALIASES = {
    "dev-inbox": "dev-workitem",
    "dev-clarify": "dev-workitem",
    "dev-backfill": "dev-workitem",
}
STORY_CLASSES = {
    "functional-development",
    "deployment-implementation",
    "data-migration",
    "compliance-retrofit",
    "platform-integration",
    "fault-troubleshooting",
}
SKILL_BULLET_RE = re.compile(r"^(- 匹配 Skill[：:])\s*(.*)$", re.M)
SKILL_PATH_RE = re.compile(r"(?:^|/)(?:\.claude/)?skills/([A-Za-z0-9_-]+)/")
SKILL_MD_RE = re.compile(r"(?:^|/)(?:\.claude/)?skills/([A-Za-z0-9_-]+)/SKILL\.md(?:$|[?#])")
PERSONAL_SKILL_RE = re.compile(r"^/(?:Users|home)/[^/]+/\.claude/skills/|/\.cursor/(?:plugins|skills)/")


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
    parts = re.split(r"[,，、/；;]+", raw.strip())
    skip = {"", "无", "none", "-", "（无）", "(none)", "无匹配 Skill", "无匹配Skill"}
    names: list[str] = []
    for item in parts:
        name = item.strip()
        name = re.sub(r"类$", "", name).strip()
        name = SKILL_ALIASES.get(name, name)
        if name in skip or name in STORY_CLASSES or name in names:
            continue
        names.append(name)
    return names


def _known_skill(name: str) -> bool:
    return SKILL_ALIASES.get(name, name) in KNOWN_SKILLS and name not in STORY_CLASSES


def _status_token(raw: str) -> str:
    return re.split(r"[\s（(]", raw.strip(), maxsplit=1)[0]


def _done_status(raw: str) -> bool:
    return _status_token(raw) in DONE_STATES


def _tool_input(obj: dict[str, Any]) -> dict[str, Any]:
    raw = obj.get("tool_input")
    if raw is None:
        payload = obj.get("payload")
        if isinstance(payload, dict):
            raw = payload.get("tool_input") or payload.get("toolInput")
    return raw if isinstance(raw, dict) else {}


def _path_text(obj: dict[str, Any]) -> str:
    payload = _tool_input(obj)
    parts = [
        payload.get("file_path"),
        payload.get("path"),
        payload.get("command"),
        obj.get("tool_input") if isinstance(obj.get("tool_input"), str) else "",
    ]
    return " ".join(str(item) for item in parts if item)


def _project_skill_name(path: str, *, skill_md_only: bool) -> str:
    if not path or PERSONAL_SKILL_RE.search(path.replace("\\", "/")):
        return ""
    match = SKILL_MD_RE.search(path) if skill_md_only else SKILL_PATH_RE.search(path)
    name = SKILL_ALIASES.get(match.group(1), match.group(1)) if match else ""
    return name if _known_skill(name) else ""


def skills_from_trace(trace: Path, task_id: str) -> list[str]:
    del task_id
    if not trace.is_file():
        return []
    events: list[dict[str, Any]] = []
    for line in trace.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict):
            events.append(obj)
    maintained: set[str] = set()
    for obj in events:
        tool = obj.get("tool_name") or ""
        if tool not in {"Write", "Edit", "MultiEdit"}:
            continue
        name = _project_skill_name(_path_text(obj), skill_md_only=True)
        if name:
            maintained.add(name)
    found: list[str] = []
    seen: set[str] = set()

    def _add(name: str) -> None:
        name = SKILL_ALIASES.get(name, name)
        if _known_skill(name) and name not in seen and name not in maintained:
            seen.add(name)
            found.append(name)

    for obj in events:
        tool = obj.get("tool_name") or obj.get("event") or ""
        payload = _tool_input(obj)
        blob = _path_text(obj)
        if tool in {"Skill", "skill_tool"}:
            _add(str(payload.get("skill") or payload.get("name") or obj.get("name") or "").strip())
            continue
        if tool == "Read":
            _add(_project_skill_name(blob, skill_md_only=True))
            if re.search(r"git-commit\.sh|skills/git-commit/", blob):
                _add("git-commit")
            continue
        if tool == "Bash" and re.search(r"git-commit\.sh|skills/git-commit/", blob):
            _add("git-commit")
    return found


def _recorded_skills(text: str) -> list[str]:
    return [name for name in _split_names(_bullet(text, "匹配 Skill")) if _known_skill(name)]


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
    if not _done_status(status):
        return None
    task_id = _field(text, "任务编号") or record.stem
    if not task_id:
        return None
    trace = runs_dir / "raw" / task_id / "trace.jsonl"
    if not trace.is_file():
        return None
    mentioned = skills_from_trace(trace, task_id)
    matched = _recorded_skills(text)
    used = mentioned or matched
    if not used:
        return None
    prompt = "\n".join(
        [
            "frozen task summary (task-derived). task_id=%s status=%s."
            % (task_id, _status_token(status)),
            "used skills: %s." % ", ".join(used),
            "Extract only named skills.",
        ]
    )
    raw = trace.read_text(encoding="utf-8")
    if any(line.strip() and line.strip() in prompt for line in raw.splitlines()):
        raise DatasetError("prompt copied raw trace from %s" % task_id)
    return {
        "id": task_id,
        "family": used[0],
        "prompt": prompt,
        "ground_truth": ",".join(used),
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


def _skill_line(names: list[str]) -> str:
    return ", ".join(names) if names else "无"


def _apply_skill_bullet(text: str, names: list[str]) -> str:
    value = _skill_line(names)
    if SKILL_BULLET_RE.search(text):
        return SKILL_BULLET_RE.sub(r"\1" + value, text, count=1)
    section = "## 能力发现与影响分析\n\n- 匹配 Skill：%s\n" % value
    if "## 能力发现与影响分析" in text:
        return text.replace("## 能力发现与影响分析", "## 能力发现与影响分析\n\n- 匹配 Skill：%s" % value, 1)
    return text.rstrip() + "\n\n" + section


def writeback_skills(runs_dir: Path, *, include_archive: bool = True) -> dict[str, Any]:
    if not runs_dir.is_dir():
        raise DatasetError("runs dir missing: %s" % runs_dir)
    updated = 0
    skipped = 0
    for record in _iter_run_records(runs_dir, include_archive):
        text = record.read_text(encoding="utf-8")
        if "<!-- aegis:sample-fixture -->" in text:
            skipped += 1
            continue
        task_id = _field(text, "任务编号") or record.stem
        if not task_id:
            skipped += 1
            continue
        names = skills_from_trace(runs_dir / "raw" / task_id / "trace.jsonl", task_id)
        if not names:
            names = _recorded_skills(text)
        next_text = _apply_skill_bullet(text, names)
        if next_text == text:
            skipped += 1
            continue
        record.write_text(next_text, encoding="utf-8")
        updated += 1
    return {"updated": updated, "skipped": skipped}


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
        used = [item for item in case["ground_truth"].split(",") if item]
        if target and target not in used:
            skipped += 1
            continue
        case["family"] = target or case["family"]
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
        "reason": "" if ready else "need at least 3 completed tasks with traces that used %s" % (target or "a named skill"),
        "eligible": len(eligible),
        "skipped": skipped,
        "dataset": dataset,
        "business_benefit_claimed": False,
        "target": target,
    }


def exam_paths(repo_root: Path, target: str) -> dict[str, Path]:
    eval_dir = Path(repo_root) / "maintainer" / "eval" / target / "offline"
    return {
        "dir": eval_dir,
        "runner": eval_dir / "runner.py",
        "score": eval_dir / "score.py",
        "dataset": eval_dir / "dataset.json",
        "empty": eval_dir / "SKILL.empty.md",
    }


def bind_exam_dataset(exam: Path, score: Path, output: Path) -> Path:
    data = json.loads(exam.read_text(encoding="utf-8"))
    command = "%s %s" % (shlex.quote(sys.executable), shlex.quote(str(score)))
    for case in data.get("cases", []):
        if not isinstance(case, dict):
            continue
        verify = case.setdefault("verify", {})
        if not isinstance(verify, dict):
            verify = {}
            case["verify"] = verify
        if verify.get("command") in (None, "", "score"):
            verify["command"] = command
        verify.setdefault("cwd", ".")
        verify.setdefault("critical_command", "test -f output.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return output


def bind_pilot_score_dataset(exam: Path, score_script: Path, output: Path) -> Path:
    data = json.loads(exam.read_text(encoding="utf-8"))
    for case in data.get("cases", []):
        if not isinstance(case, dict):
            continue
        verify = case.setdefault("verify", {})
        if not isinstance(verify, dict):
            verify = {}
            case["verify"] = verify
        if verify.get("command") in (None, "", "score"):
            ground_truth = str(case.get("ground_truth") or "")
            verify["command"] = "%s %s %s" % (
                shlex.quote(sys.executable),
                shlex.quote(str(score_script)),
                shlex.quote(ground_truth),
            )
        verify["cwd"] = "."
        verify.setdefault("critical_command", "test -f output.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return output


def _relpath(path: Path, repo_root: Path) -> str:
    try:
        return str(path.relative_to(repo_root))
    except ValueError:
        return str(path)


def make_loop_defaults(
    *,
    target: str,
    dataset: Path,
    output_dir: Path,
    repo_root: Path | None = None,
) -> dict[str, Any]:
    if not target:
        raise DatasetError("target required")
    if repo_root is None:
        raise DatasetError("repo_root required to resolve task exam")
    if not dataset.is_file():
        raise DatasetError("dataset missing: %s" % dataset)
    root = Path(repo_root)
    paths = exam_paths(root, target)
    missing = [name for name in ("runner", "score", "dataset") if not paths[name].is_file()]
    if missing:
        raise DatasetError(
            "PendingEvaluation: no task exam for %s (need maintainer/eval/%s/offline/{runner.py,score.py,dataset.json})"
            % (target, target)
        )
    output_dir.mkdir(parents=True, exist_ok=True)
    bound = bind_exam_dataset(paths["dataset"], paths["score"], output_dir / "exam-dataset.json")
    empty = paths["empty"] if paths["empty"].is_file() else output_dir / "SKILL.empty.md"
    if not paths["empty"].is_file() and not empty.exists():
        empty.write_text("# empty\n", encoding="utf-8")
    defaults = {
        "pilot_skill": target,
        "dataset": _relpath(bound, root),
        "runner": _relpath(paths["runner"], root),
        "empty_skill": _relpath(empty, root),
        "model": "offline-compile-v1",
        "environment": "macos-sandbox",
        "budget": "no-model-call",
        "isolation": "sandbox",
        "sample_class": "task-derived",
        "business_benefit": False,
        "evolution_id": "task-derived-%s" % target,
    }
    (output_dir / "defaults.json").write_text(
        json.dumps(defaults, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return defaults


def pick_evolution_target(runs_dir: Path, *, include_archive: bool = True) -> dict[str, Any]:
    counts: dict[str, int] = {}
    latest: dict[str, str] = {}
    for record in _iter_run_records(runs_dir, include_archive):
        case = _candidate(record, runs_dir)
        if case is None:
            continue
        for name in [item for item in case["ground_truth"].split(",") if item]:
            counts[name] = counts.get(name, 0) + 1
            prev = latest.get(name, "")
            if case["id"] > prev:
                latest[name] = case["id"]
    target = ""
    if counts:
        target = max(counts, key=lambda name: (counts[name], latest.get(name, ""), name))
    ready = counts.get(target, 0) >= 3
    return {
        "target": target,
        "ready": ready,
        "counts": counts,
        "use_fixture": bool(target == "wiki-maintain" and not ready),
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
    export.add_argument("--target", default="")
    export.add_argument("--output", required=True)
    export.add_argument("--report")
    export.add_argument("--include-archive", action="store_true", default=True)
    export.add_argument("--no-archive", action="store_true")
    score = sub.add_parser("score")
    score.add_argument("expected")
    writeback = sub.add_parser("writeback-skills")
    writeback.add_argument("--runs-dir", required=True)
    writeback.add_argument("--include-archive", action="store_true", default=True)
    writeback.add_argument("--no-archive", action="store_true")
    pick = sub.add_parser("pick-target")
    pick.add_argument("--runs-dir", required=True)
    pick.add_argument("--include-archive", action="store_true", default=True)
    pick.add_argument("--no-archive", action="store_true")
    defaults_cmd = sub.add_parser("make-defaults")
    defaults_cmd.add_argument("--target", required=True)
    defaults_cmd.add_argument("--dataset", required=True)
    defaults_cmd.add_argument("--output-dir", required=True)
    defaults_cmd.add_argument("--repo-root", default=".")
    args = parser.parse_args(argv)
    if args.cmd == "score":
        return score_output(args.expected)
    if args.cmd == "make-defaults":
        try:
            result = make_loop_defaults(
                target=args.target,
                dataset=Path(args.dataset),
                output_dir=Path(args.output_dir),
                repo_root=Path(args.repo_root).resolve(),
            )
        except DatasetError as exc:
            print(str(exc), file=sys.stderr)
            return 2
        print(json.dumps({"defaults": str(Path(args.output_dir) / "defaults.json"), "target": result["pilot_skill"]}, ensure_ascii=False))
        return 0
    if args.cmd == "pick-target":
        try:
            result = pick_evolution_target(Path(args.runs_dir), include_archive=not args.no_archive)
        except DatasetError as exc:
            print(str(exc), file=sys.stderr)
            return 2
        print(json.dumps(result, ensure_ascii=False))
        return 0 if result["target"] else 1
    if args.cmd == "writeback-skills":
        try:
            result = writeback_skills(Path(args.runs_dir), include_archive=not args.no_archive)
        except DatasetError as exc:
            print(str(exc), file=sys.stderr)
            return 2
        print(json.dumps(result, ensure_ascii=False))
        return 0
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
