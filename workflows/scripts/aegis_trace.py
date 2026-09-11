#!/usr/bin/env python3
"""Append-only raw execution traces for Aegis tasks and skill evolution rollouts."""

from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import math
import os
import re
import sys
import threading
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator, Mapping, Sequence

_THREAD_LOCKS_GUARD = threading.Lock()
_THREAD_LOCKS: dict[str, threading.Lock] = {}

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
REQUIRED_CAPTURE_HOOKS = (
    ("UserPromptSubmit", "user-prompt-trace-capture"),
    ("PostToolUse", "post-tool-trace-capture"),
    ("Stop", "stop-transcript-capture"),
)
SEEN_EVENT_LIMIT = 2000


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


def _active_task_file(runs_dir: Path) -> Path:
    return runs_dir / ".active-task"


def _read_active_task(runs_dir: Path) -> str | None:
    path = _active_task_file(runs_dir)
    if not path.is_file():
        return None
    task_id = path.read_text(encoding="utf-8").strip()
    return task_id or None


def _find_run_record(runs_dir: Path, task_id: str) -> Path | None:
    for candidate in (runs_dir / f"{task_id}.md", runs_dir / "archive" / f"{task_id}.md"):
        if candidate.is_file():
            return candidate
    return None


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
    """Shared task selection: explicit → pin → unique in-progress → hotfix → unique record."""
    override = os.environ.get("AEGIS_TASK_ID", "").strip()
    if override:
        return override if _find_run_record(runs_dir, override) else None

    pinned = _read_active_task(runs_dir)
    if pinned and _find_run_record(runs_dir, pinned):
        return pinned

    records = _list_run_records(runs_dir)
    if not records:
        return None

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
    if len(records) == 1:
        return records[0].stem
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


def _thread_lock_for(path: Path) -> threading.Lock:
    key = str(path.resolve())
    with _THREAD_LOCKS_GUARD:
        lock = _THREAD_LOCKS.get(key)
        if lock is None:
            lock = threading.Lock()
            _THREAD_LOCKS[key] = lock
        return lock


@contextmanager
def _target_lock(manifest_dir: Path) -> Iterator[None]:
    manifest_dir.mkdir(parents=True, exist_ok=True)
    lock_path = manifest_dir / ".trace.lock"
    with _thread_lock_for(lock_path):
        handle = lock_path.open("a+b")
        try:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            yield
        finally:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
            handle.close()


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


def _source_event_id(payload: Mapping[str, Any] | None) -> str | None:
    if not payload:
        return None
    for key in ("uuid", "event_id", "id"):
        value = payload.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def _seen_events_path(manifest_dir: Path) -> Path:
    return manifest_dir / ".seen-events.json"


def _load_seen_events(manifest_dir: Path) -> list[str]:
    path = _seen_events_path(manifest_dir)
    if not path.is_file():
        return []
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    ids = payload.get("ids") if isinstance(payload, dict) else None
    if not isinstance(ids, list):
        return []
    return [item for item in ids if isinstance(item, str)]


def _remember_event(manifest_dir: Path, event_id: str) -> bool:
    seen = _load_seen_events(manifest_dir)
    if event_id in seen:
        return True
    seen.append(event_id)
    _write_json(manifest_dir / ".seen-events.json", {"ids": seen[-SEEN_EVENT_LIMIT:]}, exclusive=False)
    return False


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
    text: str | None = None,
    hook_payload: Mapping[str, Any] | None = None,
    source_event_id: str | None = None,
    locked: bool = False,
) -> Path | None:
    target = resolve_trace_target(runs_dir)
    if target is None and task_id:
        if not _find_run_record(runs_dir, task_id):
            return None
        trace_dir = raw_trace_dir(runs_dir, task_id)
        target = TraceTarget(
            kind="task",
            trace_file=trace_dir / "trace.jsonl",
            manifest_dir=trace_dir,
            labels={"task_id": task_id},
        )
    if target is None:
        return None

    event_id = source_event_id or _source_event_id(hook_payload)

    def _write() -> Path:
        if event_id and _remember_event(target.manifest_dir, event_id):
            return target.trace_file
        target.trace_file.parent.mkdir(parents=True, exist_ok=True)
        cleaned_input, input_truncated = _truncate(tool_input)
        cleaned_response, response_truncated = _truncate(tool_response)
        cleaned_prompt, prompt_truncated = _truncate(prompt)
        cleaned_text, text_truncated = _truncate(text)
        record: dict[str, Any] = {
            "schema_version": SCHEMA_VERSION,
            "seq": _next_seq(target.trace_file),
            "timestamp": _now_iso(),
            "event": event,
            **target.labels,
        }
        if event_id:
            record["source_event_id"] = event_id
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
        if cleaned_text is not None:
            record["text"] = cleaned_text
            record["text_truncated"] = text_truncated
        if hook_payload:
            session_id = hook_payload.get("session_id")
            if isinstance(session_id, str) and session_id:
                record["session_id"] = session_id
        with target.trace_file.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True))
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        if target.kind == "task":
            _write_task_manifest(target.manifest_dir, str(target.labels["task_id"]), target.trace_file)
        else:
            _write_case_manifest(target.manifest_dir, target.labels, target.trace_file)
        return target.trace_file

    if locked:
        return _write()
    with _target_lock(target.manifest_dir):
        return _write()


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


def _offset_state_path(manifest_dir: Path) -> Path:
    return manifest_dir / ".transcript.state.json"


def _load_offset_state(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {"byte_offset": 0, "transcript_path": ""}
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        return {"byte_offset": 0, "transcript_path": ""}
    return payload


def _extract_message_text(message: Any) -> str | None:
    if isinstance(message, str) and message.strip():
        return message
    if not isinstance(message, dict):
        return None
    content = message.get("content")
    if isinstance(content, str) and content.strip():
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if not isinstance(block, dict):
                continue
            text = block.get("text")
            if isinstance(text, str) and text.strip():
                parts.append(text)
            elif isinstance(block.get("content"), str) and block["content"].strip():
                parts.append(block["content"])
        if parts:
            return "\n".join(parts)
    return None


def _transcript_event_type(payload: Mapping[str, Any]) -> tuple[str, str] | None:
    message_type = str(payload.get("type") or "").lower()
    message = payload.get("message")
    text = _extract_message_text(message)
    if not text:
        return None
    if message_type in {"user", "human"}:
        return "transcript_user", text
    if message_type in {"assistant", "agent"}:
        return "transcript_assistant", text
    role = message.get("role") if isinstance(message, dict) else None
    if role == "user":
        return "transcript_user", text
    if role == "assistant":
        return "transcript_assistant", text
    return None


def _complete_records(chunk: bytes) -> tuple[list[bytes], int]:
    records: list[bytes] = []
    consumed = 0
    start = 0
    while True:
        newline = chunk.find(b"\n", start)
        if newline < 0:
            break
        records.append(chunk[start:newline])
        consumed = newline + 1
        start = newline + 1
    return records, consumed


def sync_transcript_delta(
    runs_dir: Path,
    transcript_path: str,
    *,
    hook_payload: Mapping[str, Any] | None = None,
) -> Path | None:
    path = Path(transcript_path).expanduser()
    if not path.is_file():
        _log_capture_skip(runs_dir, "skip transcript: file missing %s" % path)
        return None

    target = resolve_trace_target(runs_dir)
    if target is None:
        _log_capture_skip(runs_dir, "skip transcript: no trace route")
        return None

    with _target_lock(target.manifest_dir):
        state_path = _offset_state_path(target.manifest_dir)
        state = _load_offset_state(state_path)
        resolved = str(path.resolve())
        if state.get("transcript_path") and state["transcript_path"] != resolved:
            state = {"byte_offset": 0, "transcript_path": resolved}
        byte_offset = int(state.get("byte_offset") or 0)
        if byte_offset < 0:
            byte_offset = 0
        file_size = path.stat().st_size
        if file_size < byte_offset:
            append_event(
                runs_dir,
                event="trace_diagnostic",
                text="transcript truncated or rotated; resetting offset",
                hook_payload=hook_payload,
                locked=True,
            )
            byte_offset = 0

        with path.open("rb") as handle:
            handle.seek(byte_offset)
            chunk = handle.read()
        records, consumed = _complete_records(chunk)
        last_trace: Path | None = target.trace_file if target.trace_file.is_file() else None
        cursor = byte_offset
        for raw_line in records:
            line_end = cursor + len(raw_line) + 1
            try:
                line = raw_line.decode("utf-8").strip()
            except UnicodeDecodeError:
                last_trace = append_event(
                    runs_dir,
                    event="trace_diagnostic",
                    text="invalid utf-8 json line",
                    hook_payload=hook_payload,
                    source_event_id="diag:%s:%d" % (resolved, cursor),
                    locked=True,
                )
                cursor = line_end
                continue
            if not line:
                cursor = line_end
                continue
            try:
                payload = json.loads(line)
            except json.JSONDecodeError:
                last_trace = append_event(
                    runs_dir,
                    event="trace_diagnostic",
                    text="invalid json line",
                    hook_payload=hook_payload,
                    source_event_id="diag:%s:%d" % (resolved, cursor),
                    locked=True,
                )
                cursor = line_end
                continue
            cursor = line_end
            if not isinstance(payload, dict):
                continue
            parsed = _transcript_event_type(payload)
            if parsed is None:
                continue
            event, text = parsed
            source_id = _source_event_id(payload) or "pos:%s:%d" % (resolved, cursor - len(raw_line) - 1)
            last_trace = append_event(
                runs_dir,
                event=event,
                text=text,
                hook_payload=hook_payload,
                source_event_id=source_id,
                locked=True,
            )

        _write_json(
            state_path,
            {
                "schema_version": SCHEMA_VERSION,
                "transcript_path": resolved,
                "byte_offset": byte_offset + consumed,
                "updated_at": _now_iso(),
            },
            exclusive=False,
        )
        return last_trace


def _file_fingerprint(path: Path) -> str | None:
    if not path.is_file():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_settings(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return None
    return value if isinstance(value, dict) else None


def _hook_commands(settings: Mapping[str, Any], event: str) -> list[str]:
    commands: list[str] = []
    blocks = settings.get("hooks")
    if not isinstance(blocks, dict):
        return commands
    entries = blocks.get(event)
    if not isinstance(entries, list):
        return commands
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        hooks = entry.get("hooks")
        if not isinstance(hooks, list):
            continue
        for hook in hooks:
            if not isinstance(hook, dict):
                continue
            command = hook.get("command")
            if isinstance(command, str) and command.strip():
                commands.append(command)
    return commands


def _hook_registered(settings: Mapping[str, Any], event: str, script: str) -> bool:
    return any(script in command for command in _hook_commands(settings, event))


def _find_hook_script(repo_root: Path, script: str) -> Path | None:
    for candidate in (
        repo_root / ".claude" / "hooks" / ("%s.sh" % script),
        repo_root / "hooks" / ("%s.sh" % script),
    ):
        if candidate.is_file():
            return candidate
    return None


def _event_verified(runs_dir: Path) -> dict[str, bool]:
    wanted = {
        "UserPromptSubmit": {"user_prompt"},
        "PostToolUse": {"tool_use"},
        "Stop": {"transcript_user", "transcript_assistant"},
    }
    found = {event: False for event in wanted}
    raw = runs_dir / "raw"
    if not raw.is_dir():
        return found
    for trace in raw.rglob("trace.jsonl"):
        try:
            text = trace.read_text(encoding="utf-8")
        except OSError:
            continue
        for line in text.splitlines():
            if not line.strip():
                continue
            try:
                payload = json.loads(line)
            except json.JSONDecodeError:
                continue
            event = payload.get("event")
            for name, names in wanted.items():
                if event in names:
                    found[name] = True
    return found


def healthcheck_capture(runs_dir: Path, repo_root: Path) -> str:
    report = diagnose_capture(runs_dir, repo_root)
    lines = ["Raw Trace 自检"]
    lines.append("- runs: %s（%d 条 record）" % (report["runs_dir"], report["run_record_count"]))
    lines.append("- 总体: %s" % report["overall"])

    if report["trace_route"]:
        lines.append("- 路由: %s → %s" % (report["trace_route"], report["trace_file"]))
    else:
        lines.append("- 路由: 未绑定（需 in-progress run record 或 AEGIS_TASK_ID / AEGIS_EVOLUTION_*）")

    if report["ok"]:
        lines.append("- trace hooks: 已配置（%s）" % report["overall"])
    else:
        missing = []
        for name, item in report["required_hooks"].items():
            if not item.get("registered") or not item.get("present"):
                missing.append("%s/%s" % (name, item["script"]))
            elif not item.get("executable"):
                missing.append("%s/%s 不可执行" % (name, item["script"]))
        lines.append("- trace hooks: 未通过（%s）" % ("、".join(missing) or report["overall"]))

    lines.append("- settings 注册: %s" % ("ok" if report["settings_ok"] else "缺少必需 Hook"))

    if report.get("deploy_state") == "stale":
        lines.append("- .claude 同步: 过期（源与部署指纹不一致）")
    elif report.get("deploy_state") == "not_installed":
        lines.append("- .claude 同步: 未部署")

    if report["run_record_count"] > 1 and not report["resolved_task_id"] and not report["evolution_context"]:
        lines.append("- 多任务: 请 export AEGIS_TASK_ID=<编号> 或归档旧 run record")

    return "\n".join(lines)


def diagnose_capture(runs_dir: Path, repo_root: Path) -> dict[str, Any]:
    source_hooks = repo_root / "hooks"
    deployed_hooks = repo_root / ".claude" / "hooks"
    if source_hooks.is_dir():
        framework_dir = repo_root
    elif (repo_root / ".claude" / "workflows").is_dir() or deployed_hooks.is_dir():
        framework_dir = repo_root / ".claude"
    else:
        framework_dir = repo_root

    settings_candidates = [
        repo_root / ".claude" / "settings.json",
        repo_root / "settings.json",
    ]
    settings_path = next((path for path in settings_candidates if path.is_file()), None)
    settings = _load_settings(settings_path) if settings_path else None

    required: dict[str, dict[str, Any]] = {}
    for event, script in REQUIRED_CAPTURE_HOOKS:
        script_path = _find_hook_script(repo_root, script)
        required[event] = {
            "script": script,
            "registered": bool(settings and _hook_registered(settings, event, script)),
            "present": bool(script_path and script_path.is_file()),
            "executable": bool(script_path and os.access(script_path, os.X_OK)),
            "path": str(script_path) if script_path else None,
            "fingerprint": _file_fingerprint(script_path) if script_path else None,
        }

    fingerprints: dict[str, dict[str, str | None]] = {}
    stale = False
    for rel in (
        "hooks/post-tool-trace-capture.sh",
        "hooks/user-prompt-trace-capture.sh",
        "hooks/stop-transcript-capture.sh",
        "workflows/scripts/aegis_trace.py",
        "settings.json",
    ):
        src = repo_root / rel
        dst = repo_root / ".claude" / rel
        fingerprints[rel] = {"source": _file_fingerprint(src), "deployed": _file_fingerprint(dst)}
        if not src.is_file() or not dst.is_file():
            continue
        if rel == "settings.json":
            if settings_sync_plan(src, dst).get("would_change"):
                stale = True
            continue
        if fingerprints[rel]["source"] != fingerprints[rel]["deployed"]:
            stale = True

    verified = _event_verified(runs_dir)
    registered_all = all(item["registered"] and item["present"] for item in required.values())
    executable_all = all(item["executable"] for item in required.values())
    if not any(item["present"] or item["registered"] for item in required.values()):
        overall = "not_installed"
    elif not registered_all or not executable_all:
        overall = "partial"
    elif stale:
        overall = "stale"
    elif all(verified.values()):
        overall = "event_verified"
    else:
        overall = "configured"

    records = _list_run_records(runs_dir)
    evolution = resolve_evolution_context()
    task_id = resolve_active_task_id(runs_dir)
    target = resolve_trace_target(runs_dir)
    hook_candidates = [
        repo_root / ".claude" / "hooks" / "post-tool-trace-capture.sh",
        repo_root / "hooks" / "post-tool-trace-capture.sh",
    ]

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
        "required_hooks": required,
        "settings_ok": bool(settings) and all(item["registered"] for item in required.values()),
        "deploy_fingerprints": fingerprints,
        "deploy_state": "stale" if stale else ("not_installed" if not (repo_root / ".claude" / "hooks").is_dir() and source_hooks.is_dir() else "present"),
        "event_verified": verified,
        "overall": overall,
        "ok": overall in {"configured", "event_verified"},
        "hints": [
            "Claude Code PostToolUse 使用 tool_result；UserPromptSubmit 使用 user_prompt。",
            "无 evolution 环境变量时，需存在且可唯一解析的 .aegis/runs/<task_id>.md（in-progress 或仅一条记录）。",
            "settings.json 必须按事件注册 user-prompt-trace-capture / post-tool-trace-capture / stop-transcript-capture。",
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


def process_hook_payload(runs_dir: Path, payload: Mapping[str, Any]) -> Path | None:
    trace_file = append_from_hook_payload(runs_dir, payload)
    transcript_path = _payload_text(payload, "transcript_path", "transcriptPath")
    if transcript_path:
        synced = sync_transcript_delta(runs_dir, transcript_path, hook_payload=payload)
        if synced is not None:
            trace_file = synced
    return trace_file


def merge_settings(dest: Mapping[str, Any], source: Mapping[str, Any]) -> dict[str, Any]:
    merged = json.loads(json.dumps(dest))
    src = json.loads(json.dumps(source))
    if "permissions" in dest:
        merged["permissions"] = json.loads(json.dumps(dest["permissions"]))
    dest_hooks = dest.get("hooks") if isinstance(dest.get("hooks"), dict) else {}
    src_hooks = src.get("hooks") if isinstance(src.get("hooks"), dict) else {}
    result_hooks = json.loads(json.dumps(dest_hooks))
    for event, script in REQUIRED_CAPTURE_HOOKS:
        src_entries = src_hooks.get(event)
        if not isinstance(src_entries, list):
            continue
        managed = [entry for entry in src_entries if script in json.dumps(entry, ensure_ascii=False)]
        if not managed:
            continue
        existing = result_hooks.get(event)
        if not isinstance(existing, list):
            result_hooks[event] = managed
            continue
        kept = [entry for entry in existing if script not in json.dumps(entry, ensure_ascii=False)]
        result_hooks[event] = kept + managed
    merged["hooks"] = result_hooks
    return merged


def settings_sync_plan(src_settings: Path, dest_settings: Path) -> dict[str, Any]:
    source = _load_settings(src_settings) or {}
    dest = _load_settings(dest_settings) or {}
    merged = merge_settings(dest, source) if dest else source
    dest_exists = dest_settings.is_file()
    return {
        "src": str(src_settings),
        "dest": str(dest_settings),
        "dest_exists": dest_exists,
        "preserves_permissions": dest.get("permissions") == merged.get("permissions") if dest else True,
        "would_change": json.dumps(dest, sort_keys=True) != json.dumps(merged, sort_keys=True),
        "merged": merged,
    }


def apply_settings_sync(src_settings: Path, dest_settings: Path) -> dict[str, Any]:
    plan = settings_sync_plan(src_settings, dest_settings)
    dest_settings.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest_settings.with_name(dest_settings.name + ".tmp")
    tmp.write_text(json.dumps(plan["merged"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(dest_settings)
    plan["applied"] = True
    return plan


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

    health_parser = sub.add_parser("healthcheck", help="Print concise raw-trace readiness for SessionStart.")
    health_parser.add_argument("--runs-dir", type=_runs_dir_from_arg, required=True)
    health_parser.add_argument("--repo-root", type=_runs_dir_from_arg, default=Path.cwd())

    sync_parser = sub.add_parser("settings-sync", help="Diff or merge settings.json without dropping business keys.")
    sync_parser.add_argument("--src", type=_runs_dir_from_arg, required=True)
    sync_parser.add_argument("--dest", type=_runs_dir_from_arg, required=True)
    sync_parser.add_argument("--mode", choices=["diff", "apply"], default="diff")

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

    if args.command == "healthcheck":
        print(healthcheck_capture(args.runs_dir, args.repo_root))
        return 0

    if args.command == "settings-sync":
        plan = apply_settings_sync(args.src, args.dest) if args.mode == "apply" else settings_sync_plan(args.src, args.dest)
        printable = dict(plan)
        if args.mode == "diff":
            printable.pop("merged", None)
        print(json.dumps(printable, ensure_ascii=False, indent=2, sort_keys=True))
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
        trace_file = process_hook_payload(args.runs_dir, payload)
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
