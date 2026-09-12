#!/usr/bin/env python3
"""Orchestrate skill-evolution rollouts from a frozen dataset."""

from __future__ import annotations

import argparse
import hashlib
import math
import signal
import shlex
import shutil
import time
import json
import os
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping, Sequence

from aegis_trace import (
    SCHEMA_VERSION,
    case_trace_dir,
    evolution_root,
    init_evolution,
    init_iteration,
    iteration_dir,
    normalize_iteration,
    record_case_outcome,
    safe_id,
    _redact_text,
    _truncate,
)

DATASET_SCHEMA = 1


class IsolationError(RuntimeError):
    """Requested isolation cannot be provided or the run violated the contract."""


@dataclass
class IsolatedResult:
    returncode: int
    stdout: str
    stderr: str
    isolation: dict[str, Any] = field(default_factory=dict)


def _sandbox_exec() -> str | None:
    return shutil.which("sandbox-exec")


def describe_isolation(isolation: str, backend: str | None = None) -> dict[str, Any]:
    if isolation not in {"sandbox", "restricted"}:
        raise IsolationError("isolation must be sandbox or restricted")
    resolved = backend
    if resolved is None:
        resolved = "sandbox-exec" if _sandbox_exec() else "unavailable"
    verified = isolation == "sandbox" and resolved == "sandbox-exec"
    return {
        "level": isolation,
        "backend": resolved,
        "leak_prevention_verified": verified,
        "network": "deny",
    }


def _sandbox_profile(workdir: Path, allow_read: Sequence[Path], deny_read: Sequence[Path]) -> str:
    workdir = workdir.resolve()
    deny = [_sandbox_literal(path) for path in deny_read if path.resolve() != workdir]
    deny_block = "\n".join('  (subpath "%s")' % path for path in deny) or '  (subpath "/nonexistent-aegis-deny")'
    return """
(version 1)
(deny default)
(deny file-read*
%s
)
(allow process-exec)
(allow process-fork)
(allow signal)
(allow sysctl-read)
(allow mach-lookup)
(allow file-ioctl)
(allow file-read-metadata)
(allow file-read*)
(allow file-write*
  (subpath "%s")
  (literal "/dev/null")
)
(deny network*)
""" % (
        deny_block,
        _sandbox_literal(workdir),
    )


def _sandbox_literal(path: Path) -> str:
    return str(path.resolve()).replace("\\", "\\\\").replace('"', '\\"')


def _sandbox_popen(command: str, workdir: Path, env: Mapping[str, str]) -> subprocess.Popen[str]:
    return subprocess.Popen(
        command,
        shell=True,
        cwd=workdir,
        env=dict(env),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )


def _sandbox_communicate(process: subprocess.Popen[str], timeout: float) -> tuple[str, str]:
    try:
        return process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.communicate()
        raise


def run_isolated(
    command: str,
    workdir: Path,
    *,
    isolation: str = "sandbox",
    allow_read: Sequence[Path] = (),
    deny_read: Sequence[Path] = (),
    env: Mapping[str, str] | None = None,
    timeout: float = 300,
    backend: str | None = None,
) -> IsolatedResult:
    if type(timeout) not in (int, float) or timeout <= 0:
        raise IsolationError("timeout must be finite and positive")
    workdir = workdir.resolve()
    workdir.mkdir(parents=True, exist_ok=True)
    status = describe_isolation(isolation, backend=backend)
    runtime_env = dict(env or os.environ)
    if isolation == "restricted":
        process = _sandbox_popen(command, workdir, runtime_env)
        stdout, stderr = _sandbox_communicate(process, timeout)
        return IsolatedResult(process.returncode, stdout, stderr, status)
    if status["backend"] != "sandbox-exec":
        raise IsolationError("sandbox backend unavailable; refuse to run as trusted")
    helper = shutil.which("sandbox-exec")
    if not helper:
        raise IsolationError("sandbox-exec not found")
    profile = workdir / ".aegis-sandbox.sb"
    profile.write_text(_sandbox_profile(workdir, allow_read, deny_read), encoding="utf-8")
    process = subprocess.Popen(
        [helper, "-f", str(profile), "/bin/bash", "-lc", command],
        cwd=workdir,
        env=runtime_env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    stdout, stderr = _sandbox_communicate(process, timeout)
    return IsolatedResult(process.returncode, stdout, stderr, status)


def _invalid(message: str) -> argparse.ArgumentTypeError:
    return argparse.ArgumentTypeError(message)


def _load_json(path: Path) -> dict[str, Any]:
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError(f"duplicate JSON key: {key}")
            result[key] = value
        return result
    def invalid_constant(value):
        raise ValueError(f"non-finite JSON value: {value}")
    payload = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=pairs, parse_constant=invalid_constant)
    if not isinstance(payload, dict):
        raise ValueError("dataset must be a JSON object")
    return payload


def load_dataset(path: Path) -> dict[str, Any]:
    payload = _load_json(path)
    if payload.get("schema_version") != DATASET_SCHEMA:
        raise ValueError("dataset.schema_version must be %d" % DATASET_SCHEMA)
    for key in ("dataset_id", "dataset_version", "target", "cases"):
        if not payload.get(key):
            raise ValueError("dataset.%s is required" % key)
    cases = payload["cases"]
    if not isinstance(cases, list) or not cases:
        raise ValueError("dataset.cases must be a non-empty list")
    seen: set[str] = set()
    for index, case in enumerate(cases):
        if not isinstance(case, dict):
            raise ValueError("cases[%d] must be an object" % index)
        case_id = case.get("id")
        if not isinstance(case_id, str) or not case_id.strip():
            raise ValueError("cases[%d].id is required" % index)
        safe_id(case_id)
        if case_id in seen:
            raise ValueError("duplicate case id: %s" % case_id)
        seen.add(case_id)
        if not isinstance(case.get("prompt"), str) or not case["prompt"].strip():
            raise ValueError("cases[%d].prompt is required" % index)
        split = case.get("split", "train")
        if split not in {"train", "validation", "holdout"}:
            raise ValueError("cases[%d].split is invalid" % index)
    return payload


def cases_for_split(dataset: Mapping[str, Any], split: str) -> list[dict[str, Any]]:
    return [case for case in dataset["cases"] if case.get("split", "train") == split]


def _input_path(runs_dir: Path, evolution_id: str, iteration: str, case_id: str) -> Path:
    return case_trace_dir(runs_dir, evolution_id, iteration, case_id) / "input.json"


def _payload_digest(payload: Mapping[str, Any]) -> str:
    return hashlib.sha256(json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def _public_input(case: Mapping[str, Any]) -> dict[str, Any]:
    return {"schema_version": SCHEMA_VERSION, "case_id": case["id"],
            "split": case.get("split", "train"), "prompt": case["prompt"], "immutable": True}


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _tree_digest(path: Path) -> str:
    if path.is_symlink():
        raise ValueError("frozen source cannot be a symlink")
    if path.is_file():
        return _digest(path)
    if not path.is_dir():
        raise ValueError("missing frozen source: %s" % path)
    digest = hashlib.sha256()
    for item in sorted(path.rglob("*")):
        if item.is_symlink():
            raise ValueError("frozen tree cannot contain symlinks")
        if item.is_file():
            digest.update(json.dumps([item.relative_to(path).as_posix(), _digest(item)]).encode())
    return digest.hexdigest()


def _write_frozen(path: Path, payload: Mapping[str, Any]) -> None:
    if path.exists():
        if _load_json(path) != payload:
            raise ValueError("frozen input conflict: %s; use a new iteration" % path)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)
        handle.write("\n")


def write_case_input(runs_dir: Path, evolution_id: str, iteration: str,
                     case: Mapping[str, Any]) -> Path:
    path = _input_path(runs_dir, evolution_id, iteration, str(case["id"]))
    _write_frozen(path, _public_input(case))
    # Answers/scorers are kept out of the runner input. This is data separation,
    # not an OS sandbox: an untrusted runner still needs a restricted runtime.
    grading = iteration_dir(runs_dir, evolution_id, iteration) / "_grading" / (str(case["id"]) + ".json")
    _write_frozen(grading, {key: case[key] for key in ("ground_truth", "verify") if key in case})
    return path


def sync_iteration(runs_dir: Path, dataset_path: Path, *, evolution_id: str,
                   iteration: str | int, split: str, skill_version: str,
                   model: str | None = None, environment: str | None = None,
                   budget: str | None = None, skill_path: Path | None = None,
                   workspace_template: Path | None = None) -> Path:
    dataset = load_dataset(dataset_path)
    cases = cases_for_split(dataset, split)
    if not cases:
        raise ValueError("dataset has no cases for split=%s" % split)
    for name, value in (("skill_version", skill_version), ("model", model), ("environment", environment), ("budget", budget)):
        if value is not None and (not isinstance(value, str) or not value.strip()):
            raise ValueError(f"{name} must be a non-empty string")
    if split != "train" and (not all((model, environment, budget)) or
            (skill_path is None and skill_version not in {"no-skill", "no-pattern"})):
        raise ValueError("validation/holdout need frozen model/environment/budget and --skill-path (or no-skill/no-pattern)")
    expected_evolution = {key: dataset[key] for key in ("target", "dataset_id", "dataset_version")}
    evolution_manifest = evolution_root(runs_dir, evolution_id) / "manifest.json"
    if evolution_manifest.exists():
        existing = _load_json(evolution_manifest)
        if any(existing.get(key) != value for key, value in expected_evolution.items()):
            raise ValueError("evolution dataset/target conflict; use a new evolution")
    else:
        init_evolution(runs_dir, evolution_id=evolution_id, **expected_evolution)
    normalized = normalize_iteration(iteration)
    iter_dir = iteration_dir(runs_dir, evolution_id, normalized)
    iter_manifest = iter_dir / "manifest.json"
    expected = dict(split=split, skill_version=skill_version, cases=[case["id"] for case in cases])
    binding = {"schema_version": 1, **expected_evolution, "dataset_sha256": _digest(dataset_path),
               **expected, "model": model, "environment": environment, "budget": budget,
               "skill_path": str(skill_path.resolve()) if skill_path else None,
               "skill_sha256": _tree_digest(skill_path) if skill_path else None,
               "workspace_template": str(workspace_template.resolve()) if workspace_template else None,
               "workspace_sha256": _tree_digest(workspace_template) if workspace_template else None,
               "case_fingerprints": {case["id"]: {
                   "input": _payload_digest(_public_input(case)),
                   "grading": _payload_digest({key: case[key] for key in ("ground_truth", "verify") if key in case}),
               } for case in cases}}
    if iter_manifest.exists():
        existing = _load_json(iter_manifest)
        if any(existing.get(key) != value for key, value in expected.items()):
            raise ValueError("iteration split/version/case conflict; use a new iteration")
        if not (iter_dir / "binding.json").is_file():
            raise ValueError("legacy iteration lacks frozen binding; use a new iteration")
        if _load_json(iter_dir / "binding.json") != binding:
            raise ValueError("execution binding conflict; use a new iteration")
    else:
        init_iteration(runs_dir, evolution_id=evolution_id, iteration=normalized, **expected)
        _write_frozen(iter_dir / "binding.json", binding)
    for case in cases:
        write_case_input(runs_dir, evolution_id, normalized, case)
    return iter_manifest


def _binding(runs_dir: Path, evolution_id: str, iteration: str | int) -> dict[str, Any]:
    root = iteration_dir(runs_dir, evolution_id, iteration)
    binding = _load_json(root / "binding.json")
    manifest = _load_json(root / "manifest.json")
    if any(binding.get(key) != manifest.get(key) for key in ("split", "skill_version", "cases")):
        raise ValueError("iteration manifest differs from binding")
    for path_key, hash_key in (("skill_path", "skill_sha256"), ("workspace_template", "workspace_sha256")):
        if binding.get(path_key) and _tree_digest(Path(binding[path_key])) != binding[hash_key]:
            raise ValueError("frozen %s content changed" % path_key)
    for case_id, hashes in binding["case_fingerprints"].items():
        for path, expected in ((root / "cases" / safe_id(case_id) / "input.json", hashes["input"]),
                               (root / "_grading" / (safe_id(case_id) + ".json"), hashes["grading"])):
            if _payload_digest(_load_json(path)) != expected:
                raise ValueError("frozen case/scorer content changed")
    return binding


def _read_case_input(path: Path) -> dict[str, Any]:
    return _load_json(path)


def case_status(runs_dir: Path, evolution_id: str, iteration: str, case_id: str) -> dict[str, Any]:
    case_dir = case_trace_dir(runs_dir, evolution_id, iteration, case_id)
    return {
        "case_id": case_id,
        "has_input": (case_dir / "input.json").is_file(),
        "has_trace": (case_dir / "trace.jsonl").is_file(),
        "has_outcome": (case_dir / "outcome.json").is_file(),
    }


def list_case_statuses(
    runs_dir: Path,
    evolution_id: str,
    iteration: str | int,
) -> list[dict[str, Any]]:
    normalized = normalize_iteration(iteration)
    manifest = _load_json(iteration_dir(runs_dir, evolution_id, normalized) / "manifest.json")
    return [case_status(runs_dir, evolution_id, normalized, case_id) for case_id in manifest["cases"]]


def count_tool_calls(trace_file: Path) -> int | None:
    if not trace_file.is_file() or not trace_file.stat().st_size:
        return None
    count = 0
    for line in trace_file.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        payload = json.loads(line)
        if payload.get("event") == "tool_use":
            count += 1
    return count


def _case_env(evolution_id: str, iteration: str, case_id: str, prompt: str) -> dict[str, str]:
    env = os.environ.copy()
    env["AEGIS_EVOLUTION_ID"] = evolution_id
    env["AEGIS_ITERATION"] = str(int(iteration))
    env["AEGIS_CASE_ID"] = case_id
    env["AEGIS_CASE_PROMPT"] = prompt
    env["AEGIS_EVOLUTION_ROLE"] = "inference"
    env.pop("AEGIS_TASK_ID", None)
    return env


def _run_command(command: str, workdir: Path, *, env=None, timeout=300):
    if type(timeout) not in (int, float) or not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("command timeout must be finite and positive")
    # Kill the process group, including children of the shell, on timeout.
    process = subprocess.Popen(command, shell=True, cwd=workdir, env=env,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               text=True, start_new_session=True)
    try:
        stdout, stderr = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.communicate()
        raise
    return subprocess.CompletedProcess(command, process.returncode, stdout, stderr)


def run_verify(case_input: Mapping[str, Any], repo_root: Path) -> tuple[bool, str]:
    verify = case_input.get("verify")
    if not isinstance(verify, dict):
        raise ValueError("case has no verify block")
    command = verify.get("command")
    if not isinstance(command, str) or not command.strip():
        raise ValueError("verify.command is required")
    cwd = verify.get("cwd", ".")
    workdir = (repo_root / cwd).resolve()
    if not workdir.is_relative_to(repo_root.resolve()):
        raise ValueError("verify.cwd must stay within the case workspace")
    completed = _run_command(command, workdir, timeout=verify.get("timeout_seconds", 300))
    output = (completed.stdout or "") + (completed.stderr or "")
    return completed.returncode == 0, output.strip()


def verify_and_record(
    runs_dir: Path,
    repo_root: Path,
    *,
    evolution_id: str,
    iteration: str | int,
    case_id: str,
) -> Path:
    normalized = normalize_iteration(iteration)
    case_dir = case_trace_dir(runs_dir, evolution_id, normalized, case_id)
    _binding(runs_dir, evolution_id, normalized)
    if (case_dir / "outcome.json").exists():
        raise ValueError("outcome already recorded; verifier will not be rerun")
    grading_path = iteration_dir(runs_dir, evolution_id, normalized) / "_grading" / (safe_id(case_id) + ".json")
    case_input = _load_json(grading_path)
    success, output = run_verify(case_input, repo_root)
    critical = None
    verify = case_input.get("verify", {})
    if verify.get("critical_command"):
        critical_ok, _ = run_verify({"verify": {**verify, "command": verify["critical_command"]}}, repo_root)
        critical = 0 if critical_ok else 1
    execution_path = case_dir / "execution.json"
    execution = _load_json(execution_path) if execution_path.exists() else {}
    return record_case_outcome(
        runs_dir,
        evolution_id=evolution_id,
        iteration=normalized,
        case_id=case_id,
        success=success,
        prediction=output or None,
        ground_truth=str(case_input.get("ground_truth")) if case_input.get("ground_truth") is not None else None,
        score=1.0 if success else 0.0,
        critical_errors=critical,
        duration_seconds=execution.get("duration_seconds"),
    )


def next_pending_case(
    runs_dir: Path,
    evolution_id: str,
    iteration: str | int,
) -> dict[str, Any] | None:
    normalized = normalize_iteration(iteration)
    for status in list_case_statuses(runs_dir, evolution_id, normalized):
        if status["has_outcome"]:
            continue
        case_id = status["case_id"]
        case_input = _read_case_input(_input_path(runs_dir, evolution_id, normalized, case_id))
        return {
            "evolution_id": evolution_id,
            "iteration": normalized,
            "case_id": case_id,
            "prompt": case_input["prompt"],
            "status": status,
        }
    return None


def _protected_paths(runs_dir: Path, evolution_id: str, iteration: str, case_id: str) -> list[Path]:
    root = iteration_dir(runs_dir, evolution_id, iteration)
    protected = [root / "_grading", root / "workspaces"]
    wiki = runs_dir.parent / "wiki"
    if wiki.is_dir():
        protected.append(wiki)
    home = Path.home()
    protected.extend([home / ".ssh", home / ".aws", home / ".config"])
    current = (root / "workspaces" / case_id).resolve()
    return [path for path in protected if path.resolve() != current]


def observe_call(env: Mapping[str, str] | None = None, payload: Mapping[str, Any] | None = None) -> dict[str, Any]:
    source = dict(env or {})
    if payload:
        for key, value in payload.items():
            if value is not None:
                source[str(key)] = value
    requested = source.get("AEGIS_REQUESTED_MODEL") or source.get("requested_model")
    observed = source.get("AEGIS_OBSERVED_MODEL") or source.get("observed_model") or source.get("model")
    tokens = source.get("AEGIS_OBSERVED_TOKENS") or source.get("tokens")
    request_id = source.get("AEGIS_REQUEST_ID") or source.get("request_id")
    client = source.get("AEGIS_CLIENT_VERSION") or source.get("client_version")
    retries = source.get("AEGIS_RETRIES") or source.get("retries")
    cache = source.get("AEGIS_CACHE") or source.get("cache")
    parsed_tokens = None
    if tokens not in (None, "", "unknown"):
        try:
            parsed_tokens = int(tokens)
        except (TypeError, ValueError):
            parsed_tokens = None
    mismatch = bool(requested and observed and str(requested) != str(observed))
    return {
        "requested_model": requested or None,
        "observed_model": observed or None,
        "request_id": _redact_text(str(request_id)) if request_id else None,
        "client_version": client or None,
        "tokens": parsed_tokens,
        "retries": retries if retries not in (None, "") else None,
        "cache": cache if cache not in (None, "") else None,
        "identity_mismatch": mismatch,
        "price_version": source.get("AEGIS_PRICE_VERSION") or None,
        "cost": None,
    }


def run_batch(runs_dir: Path, repo_root: Path, *, evolution_id: str,
              iteration: str | int, runner: str | None, verify_only: bool,
              timeout_seconds: float = 300, isolation: str = "sandbox") -> int:
    normalized = normalize_iteration(iteration)
    binding = _binding(runs_dir, evolution_id, normalized)
    if not verify_only and not runner:
        raise ValueError("specify --runner or explicit --verify-only")
    if timeout_seconds <= 0 or not math.isfinite(timeout_seconds):
        raise ValueError("timeout must be finite and positive")
    if not binding.get("workspace_template"):
        raise ValueError("run-batch requires --workspace-template frozen by sync")
    template = Path(binding["workspace_template"])
    if not template.is_dir():
        raise ValueError("workspace template must be a directory")
    failed = 0
    for status in list_case_statuses(runs_dir, evolution_id, normalized):
        if status["has_outcome"]:
            continue
        case_id = status["case_id"]
        case_dir = case_trace_dir(runs_dir, evolution_id, normalized, case_id)
        workspace = iteration_dir(runs_dir, evolution_id, normalized) / "workspaces" / case_id
        case_input = _read_case_input(case_dir / "input.json")
        if not verify_only:
            # A failed/interrupted attempt cannot silently reuse mutated files.
            # Start a new iteration to retry it from a fresh baseline.
            shutil.copytree(template, workspace)
            env = _case_env(evolution_id, normalized, case_id, case_input["prompt"])
            env["AEGIS_RUNS_DIR"] = str(runs_dir.resolve())
            if binding.get("skill_path"):
                env["AEGIS_SKILL_PATH"] = binding["skill_path"]
            started = time.monotonic()
            isolation_status = describe_isolation(isolation)
            allow = []
            if binding.get("skill_path"):
                allow.append(Path(binding["skill_path"]))
            try:
                result = run_isolated(
                    runner,
                    workspace,
                    isolation=isolation,
                    allow_read=allow,
                    deny_read=_protected_paths(runs_dir, evolution_id, normalized, case_id),
                    env=env,
                    timeout=timeout_seconds,
                )
                returncode = result.returncode
                output = (result.stdout or "") + (result.stderr or "")
                isolation_status = result.isolation
            except subprocess.TimeoutExpired:
                returncode, output = 124, "runner timeout"
            except IsolationError as exc:
                print(str(exc), file=sys.stderr)
                return 2
            observation = observe_call(env)
            _write_frozen(case_dir / "execution.json", {
                "runner_returncode": returncode, "duration_seconds": time.monotonic() - started,
                "output": _truncate(output)[0], "binding_sha256": _digest(iteration_dir(runs_dir, evolution_id, normalized) / "binding.json"),
                "isolation": isolation_status,
                "observation": observation,
            })
            if returncode != 0:
                failed += 1
                continue
        elif not (case_dir / "execution.json").exists() or not workspace.is_dir():
            raise ValueError("verify-only requires an existing recorded execution and workspace")
        elif _load_json(case_dir / "execution.json")["runner_returncode"] != 0:
            raise ValueError("cannot score a failed runner; use a new iteration")
        try:
            verify_and_record(runs_dir, workspace, evolution_id=evolution_id,
                              iteration=normalized, case_id=case_id)
        except (ValueError, subprocess.TimeoutExpired) as exc:
            print(f"unscored {case_id}: {exc}", file=sys.stderr)
            failed += 1
    return 2 if failed else 0


def export_eval_records(
    runs_dir: Path,
    *,
    evolution_id: str,
    iteration: str | int,
    dataset_path: Path,
    target: str,
    skill_version: str,
    model: str,
    environment: str,
    budget: str,
    split: str,
    result_dir: Path | None = None,
) -> dict[str, Any]:
    dataset = load_dataset(dataset_path)
    normalized = normalize_iteration(iteration)
    binding = _binding(runs_dir, evolution_id, normalized)
    supplied = dict(target=target, skill_version=skill_version, model=model,
                    environment=environment, budget=budget, split=split)
    if any(not binding.get(key) or binding[key] != value for key, value in supplied.items()):
        raise ValueError("export metadata does not match frozen execution binding")
    if _digest(dataset_path) != binding["dataset_sha256"]:
        raise ValueError("dataset differs from frozen execution binding")
    if [case["id"] for case in cases_for_split(dataset, split)] != binding["cases"]:
        raise ValueError("export cases differ from frozen iteration")
    records: list[dict[str, Any]] = []
    for case in cases_for_split(dataset, split):
        case_id = str(case["id"])
        case_dir = case_trace_dir(runs_dir, evolution_id, normalized, case_id)
        outcome_file = case_dir / "outcome.json"
        trace_file = case_dir / "trace.jsonl"
        if not outcome_file.is_file():
            raise ValueError("missing outcome for case: %s" % case_id)
        outcome = _load_json(outcome_file)
        if type(outcome.get("success")) is not bool:
            raise ValueError("outcome.success must be a boolean")
        if (outcome.get("case_id") != case_id or outcome.get("evolution_id") != evolution_id
                or outcome.get("iteration") != int(normalized)):
            raise ValueError("outcome identity mismatch")
        evidence_path = outcome_file
        if result_dir is not None:
            evidence = os.path.relpath(evidence_path, start=result_dir)
        else:
            evidence = os.path.relpath(evidence_path, start=runs_dir)
        execution = _load_json(case_dir / "execution.json") if (case_dir / "execution.json").is_file() else {}
        observation = execution.get("observation") if isinstance(execution.get("observation"), dict) else {}
        tokens = outcome.get("tokens")
        if tokens is None:
            tokens = observation.get("tokens")
        records.append(
            {
                "case_id": case_id,
                "success": outcome["success"],
                "critical_errors": outcome.get("critical_errors"),
                "tool_calls": count_tool_calls(trace_file),
                "tokens": tokens,
                "duration_seconds": outcome.get("duration_seconds"),
                "trace_status": "present" if trace_file.is_file() and trace_file.stat().st_size else "missing",
                "trace_sha256": _digest(trace_file) if trace_file.is_file() else None,
                "evidence_sha256": _digest(outcome_file),
                "evidence": evidence,
                "requested_model": observation.get("requested_model"),
                "observed_model": observation.get("observed_model"),
                "identity_mismatch": bool(observation.get("identity_mismatch")),
            }
        )
    mismatch = any(record.get("identity_mismatch") for record in records)
    return {
        "schema_version": SCHEMA_VERSION,
        "dataset_id": dataset["dataset_id"],
        "dataset_version": dataset.get("dataset_version", "unknown"),
        "target": target,
        "skill_version": skill_version,
        "model": model,
        "environment": environment,
        "budget": budget,
        "split": split,
        "records": records,
        "identity_mismatch": mismatch,
        "provenance": {"binding_sha256": _digest(iteration_dir(runs_dir, evolution_id, normalized) / "binding.json"),
                       "dataset_sha256": binding["dataset_sha256"], "skill_sha256": binding["skill_sha256"],
                       "identity_source": "frozen-configuration plus optional provider observation; missing usage stays unknown",
                       "isolation": describe_isolation("sandbox")},
    }


def _path_arg(value: str) -> Path:
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = Path.cwd() / path
    return path.resolve()


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Skill evolution rollout harness.")
    sub = parser.add_subparsers(dest="command", required=True)

    sync_parser = sub.add_parser("sync", help="Init evolution/iteration and write case input.json files.")
    sync_parser.add_argument("--runs-dir", type=_path_arg, required=True)
    sync_parser.add_argument("--dataset", type=_path_arg, required=True)
    sync_parser.add_argument("--evolution-id", required=True)
    sync_parser.add_argument("--iteration", required=True)
    sync_parser.add_argument("--split", choices=["train", "validation", "holdout"], default="train")
    sync_parser.add_argument("--skill-version", required=True)
    for option in ("model", "environment", "budget"):
        sync_parser.add_argument("--" + option)
    sync_parser.add_argument("--skill-path", type=_path_arg)
    sync_parser.add_argument("--workspace-template", type=_path_arg)

    status_parser = sub.add_parser("status", help="Show rollout status for each case.")
    status_parser.add_argument("--runs-dir", type=_path_arg, required=True)
    status_parser.add_argument("--evolution-id", required=True)
    status_parser.add_argument("--iteration", required=True)

    next_parser = sub.add_parser("next", help="Print next pending case as JSON.")
    next_parser.add_argument("--runs-dir", type=_path_arg, required=True)
    next_parser.add_argument("--evolution-id", required=True)
    next_parser.add_argument("--iteration", required=True)

    env_parser = sub.add_parser("env", help="Print shell exports for one case.")
    env_parser.add_argument("--runs-dir", type=_path_arg, required=True)
    env_parser.add_argument("--evolution-id", required=True)
    env_parser.add_argument("--iteration", required=True)
    env_parser.add_argument("--case-id", required=True)

    verify_parser = sub.add_parser("verify-case", help="Run verify command and record outcome.")
    verify_parser.add_argument("--runs-dir", type=_path_arg, required=True)
    verify_parser.add_argument("--repo-root", type=_path_arg, default=Path.cwd())
    verify_parser.add_argument("--evolution-id", required=True)
    verify_parser.add_argument("--iteration", required=True)
    verify_parser.add_argument("--case-id", required=True)

    batch_parser = sub.add_parser("run-batch", help="Run optional runner then verify for pending cases.")
    batch_parser.add_argument("--runs-dir", type=_path_arg, required=True)
    batch_parser.add_argument("--repo-root", type=_path_arg, default=Path.cwd())
    batch_parser.add_argument("--evolution-id", required=True)
    batch_parser.add_argument("--iteration", required=True)
    batch_parser.add_argument("--runner", help="Shell command invoked per case with evolution env vars.")
    batch_parser.add_argument("--timeout-seconds", type=float, default=300)
    batch_parser.add_argument("--isolation", choices=["sandbox", "restricted"], default="sandbox")
    batch_parser.add_argument("--verify-only", action="store_true", help="Only run verify blocks.")

    export_parser = sub.add_parser("export-eval", help="Export aegis-skill-eval result JSON from outcomes.")
    export_parser.add_argument("--runs-dir", type=_path_arg, required=True)
    export_parser.add_argument("--dataset", type=_path_arg, required=True)
    export_parser.add_argument("--evolution-id", required=True)
    export_parser.add_argument("--iteration", required=True)
    export_parser.add_argument("--split", choices=["train", "validation", "holdout"], required=True)
    export_parser.add_argument("--target", required=True)
    export_parser.add_argument("--skill-version", required=True)
    export_parser.add_argument("--model", required=True)
    export_parser.add_argument("--environment", required=True)
    export_parser.add_argument("--budget", required=True)
    export_parser.add_argument("--output", type=_path_arg, required=True)

    args = parser.parse_args(argv)

    try:
        if args.command == "sync":
            manifest = sync_iteration(
                args.runs_dir,
                args.dataset,
                evolution_id=args.evolution_id,
                iteration=args.iteration,
                split=args.split,
                skill_version=args.skill_version, model=args.model, environment=args.environment,
                budget=args.budget, skill_path=args.skill_path, workspace_template=args.workspace_template,
            )
            print(str(manifest))
            return 0

        if args.command == "status":
            statuses = list_case_statuses(args.runs_dir, args.evolution_id, args.iteration)
            print(json.dumps(statuses, ensure_ascii=False, indent=2, sort_keys=True))
            return 0

        if args.command == "next":
            pending = next_pending_case(args.runs_dir, args.evolution_id, args.iteration)
            if pending is None:
                print("{}")
                return 0
            print(json.dumps(pending, ensure_ascii=False, indent=2, sort_keys=True))
            return 0

        if args.command == "env":
            normalized = normalize_iteration(args.iteration)
            case_input = _read_case_input(
                _input_path(args.runs_dir, args.evolution_id, normalized, args.case_id)
            )
            env = _case_env(args.evolution_id, normalized, args.case_id, case_input["prompt"])
            for key in (
                "AEGIS_EVOLUTION_ID",
                "AEGIS_ITERATION",
                "AEGIS_CASE_ID",
                "AEGIS_CASE_PROMPT",
                "AEGIS_EVOLUTION_ROLE",
            ):
                print("export %s=%s" % (key, shlex.quote(env[key])))
            print("unset AEGIS_TASK_ID")
            return 0

        if args.command == "verify-case":
            outcome = verify_and_record(
                args.runs_dir,
                args.repo_root,
                evolution_id=args.evolution_id,
                iteration=args.iteration,
                case_id=args.case_id,
            )
            print(str(outcome))
            return 0

        if args.command == "run-batch":
            return run_batch(
                args.runs_dir,
                args.repo_root,
                evolution_id=args.evolution_id,
                iteration=args.iteration,
                runner=args.runner,
                verify_only=args.verify_only, timeout_seconds=args.timeout_seconds,
                isolation=args.isolation,
            )

        if args.command == "export-eval":
            payload = export_eval_records(
                args.runs_dir,
                evolution_id=args.evolution_id,
                iteration=args.iteration,
                dataset_path=args.dataset,
                target=args.target,
                skill_version=args.skill_version,
                model=args.model,
                environment=args.environment,
                budget=args.budget,
                split=args.split,
                result_dir=args.output.parent,
            )
            args.output.parent.mkdir(parents=True, exist_ok=True)
            if args.output.exists():
                raise ValueError("output already exists: %s" % args.output)
            _write_frozen(args.output, payload)
            print(str(args.output))
            return 0
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        print(str(exc), file=sys.stderr)
        return 1

    raise _invalid("unsupported command: %s" % args.command)


if __name__ == "__main__":
    raise SystemExit(main())
