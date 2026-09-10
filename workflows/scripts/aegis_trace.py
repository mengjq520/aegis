#!/usr/bin/env python3
"""Append-only raw execution traces for Aegis tasks and skill evolution rollouts."""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

SCHEMA_VERSION = 1
MAX_FIELD_CHARS = 32_768
SECRET_PATTERNS = (
    re.compile(r"(?i)(api[_-]?key|access[_-]?token|secret|password|authorization)\s*[:=]\s*\S+"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{8,}\b"),
    re.compile(r"(?i)Bearer\s+[A-Za-z0-9._-]{8,}"),
)
IN_PROGRESS_STATUS = re.compile(
    r"任务状态\s*\|\s*(PENDING|ANALYZING|PLANNING|EXECUTING|VALIDATING|REVIEWING|WAITING_GATE|WAITING_HUMAN)\b"
)
IN_PROGRESS_MARKER = re.compile(
    r"当前阶段\s*\|\s*in-progress|状态：in-progress|\|\s*in-progress"
)
FIXTURE_MARKER = "<!-- aegis:sample-fixture -->"


@dataclass(frozen=True)
class TraceTarget:
    kind: str
    trace_file: Path
    manifest_dir: Path
    labels: dict[str, Any]


def _invalid(message: str) -> argparse.ArgumentTypeError:
    return argparse.ArgumentTypeError(message)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _redact_text(value: str) -> str:
    redacted = value
    for pattern in SECRET_PATTERNS:
        redacted = pattern.sub("<redacted>", redacted)
    return redacted


def _truncate(value: Any) -> tuple[Any, bool]:
    if isinstance(value, str):
        if len(value) <= MAX_FIELD_CHARS:
            return _redact_text(value), False
        return _redact_text(value[:MAX_FIELD_CHARS] + "…<truncated>"), True
    if isinstance(value, Mapping):
        out: dict[str, Any] = {}
        truncated = False
        for key, item in value.items():
            cleaned, item_truncated = _truncate(item)
            out[str(key)] = cleaned
            truncated = truncated or item_truncated
        return out, truncated
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        out_list: list[Any] = []
        truncated = False
        for item in value:
            cleaned, item_truncated = _truncate(item)
            out_list.append(cleaned)
            truncated = truncated or item_truncated
        return out_list, truncated
    return value, False


def normalize_iteration(value: str | int) -> str:
    if isinstance(value, int):
        number = value
    else:
        stripped = value.strip()
        match = re.fullmatch(r"iter-(\d+)", stripped, flags=re.IGNORECASE)
        if match:
            number = int(match.group(1))
        else:
            number = int(stripped)
    if number < 1:
        raise ValueError("iteration must be >= 1")
    return f"{number:03d}"


def safe_id(value: str) -> str:
    if not isinstance(value, str) or not value.strip() or value in {".", ".."} or any(c in value for c in ("/", "\\", "\0")):
        raise ValueError("invalid path identifier")
    return value


def evolution_root(runs_dir: Path, evolution_id: str) -> Path:
    return runs_dir / "raw" / "evolutions" / safe_id(evolution_id)


def iteration_dir(runs_dir: Path, evolution_id: str, iteration: str | int) -> Path:
    return evolution_root(runs_dir, evolution_id) / f"iter-{normalize_iteration(iteration)}"


def case_trace_dir(
    runs_dir: Path,
    evolution_id: str,
    iteration: str | int,
    case_id: str,
) -> Path:
    return iteration_dir(runs_dir, evolution_id, iteration) / "cases" / safe_id(case_id)


def raw_trace_dir(runs_dir: Path, task_id: str) -> Path:
    return runs_dir / "raw" / safe_id(task_id)


def _list_run_records(runs_dir: Path) -> list[Path]:
    if not runs_dir.is_dir():
        return []
    records: list[Path] = []
    for path in sorted(runs_dir.glob("*.md")):
        if path.name == ".gitkeep":
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if FIXTURE_MARKER in text:
            continue
        records.append(path)
    return records


def _is_in_progress(text: str) -> bool:
    if IN_PROGRESS_MARKER.search(text):
        return True
    if IN_PROGRESS_STATUS.search(text):
        return True
    if re.search(r"^status:\s*FAILED\b", text, re.MULTILINE):
        return True
    if re.search(r"任务状态\s*\|\s*FAILED\b", text):
        return True
    return False


def resolve_active_task_id(runs_dir: Path) -> str | None:
    override = os.environ.get("AEGIS_TASK_ID", "").strip()
    if override:
        return override

    records = _list_run_records(runs_dir)
    if not records:
        return None
    if len(records) == 1:
        return records[0].stem

    in_progress = [
        record
        for record in records
        if _is_in_progress(record.read_text(encoding="utf-8", errors="replace"))
    ]
    if len(in_progress) == 1:
        return in_progress[0].stem

    hotfix_matches = [record for record in in_progress if record.name.startswith("hotfix-")]
    if len(hotfix_matches) == 1:
        return hotfix_matches[0].stem
    return None


def resolve_evolution_context() -> tuple[str, str, str] | None:
    evolution_id = os.environ.get("AEGIS_EVOLUTION_ID", "").strip()
    case_id = os.environ.get("AEGIS_CASE_ID", "").strip()
    iteration_raw = os.environ.get("AEGIS_ITERATION", "").strip()
    if not (evolution_id and case_id and iteration_raw):
        return None
    return evolution_id, normalize_iteration(iteration_raw), case_id


def resolve_trace_target(runs_dir: Path) -> TraceTarget | None:
    evolution = resolve_evolution_context()
    if evolution is not None:
        evolution_id, iteration, case_id = evolution
        trace_dir = case_trace_dir(runs_dir, evolution_id, iteration, case_id)
        return TraceTarget(
            kind="evolution_case",
            trace_file=trace_dir / "trace.jsonl",
            manifest_dir=trace_dir,
            labels={
                "evolution_id": evolution_id,
                "iteration": iteration,
                "case_id": case_id,
            },
        )

    task_id = resolve_active_task_id(runs_dir)
    if not task_id:
        return None
    trace_dir = raw_trace_dir(runs_dir, task_id)
    return TraceTarget(
        kind="task",
        trace_file=trace_dir / "trace.jsonl",
        manifest_dir=trace_dir,
        labels={"task_id": task_id},
    )


def _next_seq(trace_file: Path) -> int:
    if not trace_file.is_file():
        return 1
    seq = 0
    with trace_file.open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                payload = json.loads(line)
            except json.JSONDecodeError:
                continue
            seq = max(seq, int(payload.get("seq", 0)))
    return seq + 1


def _write_json(path: Path, payload: Mapping[str, Any], *, exclusive: bool) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    flags = "x" if exclusive else "w"
    with path.open(flags, encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
        handle.write("\n")


def _write_task_manifest(trace_dir: Path, task_id: str, trace_file: Path) -> None:
    manifest = trace_dir / "manifest.json"
    if manifest.exists():
        return
    _write_json(
        manifest,
        {
            "schema_version": SCHEMA_VERSION,
            "kind": "task",
            "task_id": task_id,
            "trace_file": trace_file.name,
            "created_at": _now_iso(),
            "immutable": True,
        },
        exclusive=False,
    )


def _write_case_manifest(trace_dir: Path, labels: Mapping[str, Any], trace_file: Path) -> None:
    manifest = trace_dir / "manifest.json"
    if manifest.exists():
        return
    _write_json(
        manifest,
        {
            "schema_version": SCHEMA_VERSION,
            "kind": "evolution_case",
            "trace_file": trace_file.name,
            "created_at": _now_iso(),
            "immutable": True,
            **labels,
        },
        exclusive=False,
    )


def init_evolution(
    runs_dir: Path,
    *,
    evolution_id: str,
    target: str,
    dataset_id: str,
    dataset_version: str | None = None,
) -> Path:
    root = evolution_root(runs_dir, evolution_id)
    manifest = root / "manifest.json"
    if manifest.exists():
        raise ValueError(f"evolution already exists: {evolution_id}")
    root.mkdir(parents=True, exist_ok=True)
    payload: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "evolution",
        "evolution_id": evolution_id,
        "target": target,
        "dataset_id": dataset_id,
        "created_at": _now_iso(),
        "immutable": True,
    }
    if dataset_version:
        payload["dataset_version"] = dataset_version
    _write_json(manifest, payload, exclusive=True)
    return manifest


def init_iteration(
    runs_dir: Path,
    *,
    evolution_id: str,
    iteration: str | int,
    split: str,
    skill_version: str,
    cases: Sequence[str],
) -> Path:
    evolution_manifest = evolution_root(runs_dir, evolution_id) / "manifest.json"
    if not evolution_manifest.is_file():
        raise ValueError(f"unknown evolution: {evolution_id}")

    normalized = normalize_iteration(iteration)
    iter_path = iteration_dir(runs_dir, evolution_id, normalized)
    manifest = iter_path / "manifest.json"
    if manifest.exists():
        raise ValueError(f"iteration already exists: {evolution_id}/iter-{normalized}")

    if not cases:
        raise ValueError("cases must not be empty")
    if split not in {"train", "validation", "holdout"}:
        raise ValueError("split must be train, validation, or holdout")

    iter_path.mkdir(parents=True, exist_ok=False)
    for case_id in cases:
        case_dir = iter_path / "cases" / safe_id(case_id)
        case_dir.mkdir(parents=True, exist_ok=True)

    payload = {
        "schema_version": SCHEMA_VERSION,
        "kind": "iteration",
        "evolution_id": evolution_id,
        "iteration": int(normalized),
        "iteration_dir": f"iter-{normalized}",
        "split": split,
        "skill_version": skill_version,
        "cases": list(cases),
        "created_at": _now_iso(),
        "immutable": True,
    }
    _write_json(manifest, payload, exclusive=True)
    return manifest


def record_case_outcome(
    runs_dir: Path,
    *,
    evolution_id: str,
    iteration: str | int,
    case_id: str,
    success: bool,
    prediction: str | None = None,
    ground_truth: str | None = None,
    score: float | None = None,
    critical_errors: int | None = None,
    tokens: int | None = None,
    duration_seconds: float | None = None,
) -> Path:
    trace_dir = case_trace_dir(runs_dir, evolution_id, iteration, case_id)
    if not trace_dir.is_dir():
        raise ValueError(f"unknown case: {evolution_id}/iter-{normalize_iteration(iteration)}/{case_id}")

    if type(success) is not bool:
        raise ValueError("success must be a boolean")
    for name, value in (("critical_errors", critical_errors), ("tokens", tokens)):
        if value is not None and (type(value) is not int or value < 0):
            raise ValueError(f"{name} must be a nonnegative integer or null")
    if duration_seconds is not None and (type(duration_seconds) not in (int, float) or not math.isfinite(duration_seconds) or duration_seconds < 0):
        raise ValueError("duration_seconds must be finite and nonnegative")
    outcome_file = trace_dir / "outcome.json"
    if outcome_file.exists():
        raise ValueError(f"outcome already recorded: {case_id}")

    payload: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "evolution_id": evolution_id,
        "iteration": int(normalize_iteration(iteration)),
        "case_id": case_id,
        "success": success,
        "critical_errors": critical_errors,
        "tokens": tokens,
        "duration_seconds": duration_seconds,
        "recorded_at": _now_iso(),
        "immutable": True,
    }
    if prediction is not None:
        payload["prediction"] = prediction
    if ground_truth is not None:
        payload["ground_truth"] = ground_truth
    if score is not None:
        payload["score"] = score
    _write_json(outcome_file, payload, exclusive=True)
    return outcome_file


def append_event(
    runs_dir: Path,
    *,
    event: str,
    task_id: str | None = None,
    tool_name: str | None = None,
    tool_input: Any = None,
    tool_response: Any = None,
    prompt: str | None = None,
    hook_payload: Mapping[str, Any] | None = None,
) -> Path | None:
    target = resolve_trace_target(runs_dir)
    if target is None and task_id:
        trace_dir = raw_trace_dir(runs_dir, task_id)
        target = TraceTarget(
            kind="task",
            trace_file=trace_dir / "trace.jsonl",
            manifest_dir=trace_dir,
            labels={"task_id": task_id},
        )
    if target is None:
        return None

    target.trace_file.parent.mkdir(parents=True, exist_ok=True)

    cleaned_input, input_truncated = _truncate(tool_input)
    cleaned_response, response_truncated = _truncate(tool_response)
    cleaned_prompt, prompt_truncated = _truncate(prompt)

    record: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "seq": _next_seq(target.trace_file),
        "timestamp": _now_iso(),
        "event": event,
        **target.labels,
    }
    if tool_name:
        record["tool_name"] = tool_name
    if cleaned_input is not None:
        record["tool_input"] = cleaned_input
        record["tool_input_truncated"] = input_truncated
    if cleaned_response is not None:
        record["tool_response"] = cleaned_response
        record["tool_response_truncated"] = response_truncated
    if cleaned_prompt is not None:
        record["prompt"] = cleaned_prompt
        record["prompt_truncated"] = prompt_truncated
    if hook_payload:
        session_id = hook_payload.get("session_id")
        if isinstance(session_id, str) and session_id:
            record["session_id"] = session_id

    with target.trace_file.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True))
        handle.write("\n")

    if target.kind == "task":
        _write_task_manifest(target.manifest_dir, str(target.labels["task_id"]), target.trace_file)
    else:
        _write_case_manifest(target.manifest_dir, target.labels, target.trace_file)
    return target.trace_file


def _payload_text(payload: Mapping[str, Any], *keys: str) -> str | None:
    for key in keys:
        value = payload.get(key)
        if isinstance(value, str) and value.strip():
            return value
    return None


def _log_capture_skip(runs_dir: Path, reason: str) -> None:
    if os.environ.get("AEGIS_TRACE_DEBUG") != "1":
        return
    log_file = runs_dir / "raw" / "_capture.log"
    log_file.parent.mkdir(parents=True, exist_ok=True)
    with log_file.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write("%s %s\n" % (_now_iso(), reason))


def diagnose_capture(runs_dir: Path, repo_root: Path) -> dict[str, Any]:
    framework_dir = repo_root
    if (repo_root / ".claude" / "workflows").is_dir() or (repo_root / ".claude" / "hooks").is_dir():
        framework_dir = repo_root / ".claude"
    elif not (repo_root / "hooks").is_dir() and (repo_root / ".claude").is_dir():
        framework_dir = repo_root / ".claude"

    hook_candidates = [
        repo_root / ".claude" / "hooks" / "post-tool-trace-capture.sh",
        repo_root / "hooks" / "post-tool-trace-capture.sh",
    ]
    settings_candidates = [
        repo_root / ".claude" / "settings.json",
        repo_root / "settings.json",
    ]
    records = _list_run_records(runs_dir)
    evolution = resolve_evolution_context()
    task_id = resolve_active_task_id(runs_dir)
    target = resolve_trace_target(runs_dir)

    return {
        "repo_root": str(repo_root),
        "framework_dir": str(framework_dir),
        "runs_dir": str(runs_dir),
        "runs_dir_exists": runs_dir.is_dir(),
        "run_record_count": len(records),
        "resolved_task_id": task_id,
        "evolution_context": (
            {"evolution_id": evolution[0], "iteration": evolution[1], "case_id": evolution[2]}
            if evolution
            else None
        ),
        "trace_route": target.kind if target else None,
        "trace_file": str(target.trace_file) if target else None,
        "hook_scripts": {str(path): path.is_file() for path in hook_candidates},
        "settings_files": {str(path): path.is_file() for path in settings_candidates},
        "hints": [
            "Claude Code PostToolUse 使用 tool_result；UserPromptSubmit 使用 user_prompt。",
            "无 evolution 环境变量时，需存在且可唯一解析的 .aegis/runs/<task_id>.md（in-progress 或仅一条记录）。",
            "settings.json 必须注册 post-tool-trace-capture / user-prompt-trace-capture；业务仓同步 .claude/hooks 后重启 Claude Code。",
            "排查时可 export AEGIS_TRACE_DEBUG=1，查看 runs/raw/_capture.log。",
        ],
    }


def append_from_hook_payload(runs_dir: Path, payload: Mapping[str, Any]) -> Path | None:
    event_name = str(payload.get("hook_event_name") or payload.get("hookEventName") or "")
    if event_name == "UserPromptSubmit":
        prompt = _payload_text(payload, "user_prompt", "prompt")
        if not prompt:
            _log_capture_skip(runs_dir, "skip user_prompt: empty prompt")
            return None
        return append_event(runs_dir, event="user_prompt", prompt=prompt, hook_payload=payload)

    tool_name = _payload_text(payload, "tool_name", "toolName")
    tool_input = payload.get("tool_input")
    if tool_input is None:
        tool_input = payload.get("toolInput")
    tool_response = payload.get("tool_result")
    if tool_response is None:
        tool_response = payload.get("toolResult")
    if tool_response is None:
        tool_response = payload.get("tool_response")
    if tool_response is None:
        tool_response = payload.get("toolResponse")
    if not tool_name:
        _log_capture_skip(runs_dir, "skip tool_use: missing tool_name")
        return None
    trace_file = append_event(
        runs_dir,
        event="tool_use",
        tool_name=tool_name,
        tool_input=tool_input,
        tool_response=tool_response,
        hook_payload=payload,
    )
    if trace_file is None:
        _log_capture_skip(
            runs_dir,
            "skip tool_use: no trace route (set AEGIS_EVOLUTION_* or create/resume a run record)",
        )
    return trace_file


def _runs_dir_from_arg(value: str) -> Path:
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = Path.cwd() / path
    return path.resolve()


def _parse_cases(value: str) -> list[str]:
    cases = [item.strip() for item in value.split(",") if item.strip()]
    if not cases:
        raise _invalid("cases must not be empty")
    return cases


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Append immutable raw execution traces.")
    sub = parser.add_subparsers(dest="command", required=True)

    resolve_parser = sub.add_parser("resolve-task", help="Print active task_id if uniquely resolved.")
    resolve_parser.add_argument("--runs-dir", type=_runs_dir_from_arg, required=True)

    context_parser = sub.add_parser("resolve-context", help="Print active trace routing context as JSON.")
    context_parser.add_argument("--runs-dir", type=_runs_dir_from_arg, required=True)

    diagnose_parser = sub.add_parser("diagnose", help="Explain why raw traces may not be captured.")
    diagnose_parser.add_argument("--runs-dir", type=_runs_dir_from_arg, required=True)
    diagnose_parser.add_argument("--repo-root", type=_runs_dir_from_arg, default=Path.cwd())

    append_parser = sub.add_parser("append-hook", help="Append one event from hook JSON on stdin.")
    append_parser.add_argument("--runs-dir", type=_runs_dir_from_arg, required=True)

    evolution_init = sub.add_parser("evolution-init", help="Create an evolution raw root manifest.")
    evolution_init.add_argument("--runs-dir", type=_runs_dir_from_arg, required=True)
    evolution_init.add_argument("--evolution-id", required=True)
    evolution_init.add_argument("--target", required=True)
    evolution_init.add_argument("--dataset-id", required=True)
    evolution_init.add_argument("--dataset-version")

    iteration_init = sub.add_parser("iteration-init", help="Create iter-<k> case directories for rollouts.")
    iteration_init.add_argument("--runs-dir", type=_runs_dir_from_arg, required=True)
    iteration_init.add_argument("--evolution-id", required=True)
    iteration_init.add_argument("--iteration", required=True)
    iteration_init.add_argument("--split", choices=["train", "validation", "holdout"], required=True)
    iteration_init.add_argument("--skill-version", required=True)
    iteration_init.add_argument("--cases", type=_parse_cases, required=True)

    outcome_parser = sub.add_parser("case-outcome", help="Record immutable outcome for one rollout case.")
    outcome_parser.add_argument("--runs-dir", type=_runs_dir_from_arg, required=True)
    outcome_parser.add_argument("--evolution-id", required=True)
    outcome_parser.add_argument("--iteration", required=True)
    outcome_parser.add_argument("--case-id", required=True)
    outcome_parser.add_argument("--success", choices=["true", "false"], required=True)
    outcome_parser.add_argument("--prediction")
    outcome_parser.add_argument("--ground-truth")
    outcome_parser.add_argument("--score", type=float)
    outcome_parser.add_argument("--critical-errors", type=int)
    outcome_parser.add_argument("--tokens", type=int)
    outcome_parser.add_argument("--duration-seconds", type=float)

    args = parser.parse_args(argv)
    if args.command == "resolve-task":
        task_id = resolve_active_task_id(args.runs_dir)
        if not task_id:
            return 2
        print(task_id)
        return 0

    if args.command == "resolve-context":
        evolution = resolve_evolution_context()
        target = resolve_trace_target(args.runs_dir)
        payload: dict[str, Any] = {"route": None}
        if evolution is not None:
            evolution_id, iteration, case_id = evolution
            payload["route"] = "evolution_case"
            payload["evolution_id"] = evolution_id
            payload["iteration"] = iteration
            payload["case_id"] = case_id
            payload["trace_file"] = str(
                case_trace_dir(args.runs_dir, evolution_id, iteration, case_id) / "trace.jsonl"
            )
        elif target is not None:
            payload["route"] = target.kind
            payload["trace_file"] = str(target.trace_file)
            payload.update(target.labels)
        print(json.dumps(payload, ensure_ascii=False, sort_keys=True))
        return 0

    if args.command == "diagnose":
        report = diagnose_capture(args.runs_dir, args.repo_root)
        print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
        return 0

    if args.command == "append-hook":
        try:
            payload = json.load(sys.stdin)
        except json.JSONDecodeError as exc:
            print(f"invalid hook json: {exc}", file=sys.stderr)
            return 1
        if not isinstance(payload, dict):
            print("invalid hook json: expected object", file=sys.stderr)
            return 1
        trace_file = append_from_hook_payload(args.runs_dir, payload)
        if trace_file is None:
            return 0
        print(str(trace_file))
        return 0

    if args.command == "evolution-init":
        try:
            manifest = init_evolution(
                args.runs_dir,
                evolution_id=args.evolution_id,
                target=args.target,
                dataset_id=args.dataset_id,
                dataset_version=args.dataset_version,
            )
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            return 1
        print(str(manifest))
        return 0

    if args.command == "iteration-init":
        try:
            manifest = init_iteration(
                args.runs_dir,
                evolution_id=args.evolution_id,
                iteration=args.iteration,
                split=args.split,
                skill_version=args.skill_version,
                cases=args.cases,
            )
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            return 1
        print(str(manifest))
        return 0

    if args.command == "case-outcome":
        try:
            outcome = record_case_outcome(
                args.runs_dir,
                evolution_id=args.evolution_id,
                iteration=args.iteration,
                case_id=args.case_id,
                success=args.success == "true",
                prediction=args.prediction,
                ground_truth=args.ground_truth,
                score=args.score, critical_errors=args.critical_errors,
                tokens=args.tokens, duration_seconds=args.duration_seconds,
            )
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            return 1
        print(str(outcome))
        return 0

    raise _invalid(f"unsupported command: {args.command}")


if __name__ == "__main__":
    raise SystemExit(main())
