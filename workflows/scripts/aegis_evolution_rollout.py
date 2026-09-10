#!/usr/bin/env python3
"""Orchestrate skill-evolution rollouts from a frozen dataset."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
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
)

DATASET_SCHEMA = 1


def _invalid(message: str) -> argparse.ArgumentTypeError:
    return argparse.ArgumentTypeError(message)


def _load_json(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("dataset must be a JSON object")
    return payload


def load_dataset(path: Path) -> dict[str, Any]:
    payload = _load_json(path)
    if payload.get("schema_version") != DATASET_SCHEMA:
        raise ValueError("dataset.schema_version must be %d" % DATASET_SCHEMA)
    for key in ("dataset_id", "target", "cases"):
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


def write_case_input(
    runs_dir: Path,
    evolution_id: str,
    iteration: str,
    case: Mapping[str, Any],
) -> Path:
    case_id = str(case["id"])
    path = _input_path(runs_dir, evolution_id, iteration, case_id)
    if path.exists():
        return path
    payload = {
        "schema_version": SCHEMA_VERSION,
        "case_id": case_id,
        "split": case.get("split", "train"),
        "prompt": case["prompt"],
        "immutable": True,
    }
    if case.get("ground_truth") is not None:
        payload["ground_truth"] = case["ground_truth"]
    if case.get("verify") is not None:
        payload["verify"] = case["verify"]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


def sync_iteration(
    runs_dir: Path,
    dataset_path: Path,
    *,
    evolution_id: str,
    iteration: str | int,
    split: str,
    skill_version: str,
) -> Path:
    dataset = load_dataset(dataset_path)
    cases = cases_for_split(dataset, split)
    if not cases:
        raise ValueError("dataset has no cases for split=%s" % split)

    evolution_manifest = evolution_root(runs_dir, evolution_id) / "manifest.json"
    if not evolution_manifest.is_file():
        init_evolution(
            runs_dir,
            evolution_id=evolution_id,
            target=str(dataset["target"]),
            dataset_id=str(dataset["dataset_id"]),
            dataset_version=str(dataset["dataset_version"]) if dataset.get("dataset_version") else None,
        )

    normalized = normalize_iteration(iteration)
    iter_manifest = iteration_dir(runs_dir, evolution_id, normalized) / "manifest.json"
    if not iter_manifest.is_file():
        init_iteration(
            runs_dir,
            evolution_id=evolution_id,
            iteration=normalized,
            split=split,
            skill_version=skill_version,
            cases=[str(case["id"]) for case in cases],
        )

    for case in cases:
        write_case_input(runs_dir, evolution_id, normalized, case)
    return iter_manifest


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


def count_tool_calls(trace_file: Path) -> int:
    if not trace_file.is_file():
        return 0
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
    env.pop("AEGIS_TASK_ID", None)
    return env


def run_verify(case_input: Mapping[str, Any], repo_root: Path) -> tuple[bool, str]:
    verify = case_input.get("verify")
    if not isinstance(verify, dict):
        raise ValueError("case has no verify block")
    command = verify.get("command")
    if not isinstance(command, str) or not command.strip():
        raise ValueError("verify.command is required")
    cwd = verify.get("cwd", ".")
    workdir = (repo_root / cwd).resolve()
    completed = subprocess.run(
        command,
        shell=True,
        cwd=str(workdir),
        capture_output=True,
        text=True,
    )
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
    case_input = _read_case_input(case_dir / "input.json")
    success, output = run_verify(case_input, repo_root)
    return record_case_outcome(
        runs_dir,
        evolution_id=evolution_id,
        iteration=normalized,
        case_id=case_id,
        success=success,
        prediction=output or None,
        ground_truth=str(case_input.get("ground_truth")) if case_input.get("ground_truth") is not None else None,
        score=1.0 if success else 0.0,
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


def run_batch(
    runs_dir: Path,
    repo_root: Path,
    *,
    evolution_id: str,
    iteration: str | int,
    runner: str | None,
    verify_only: bool,
) -> int:
    normalized = normalize_iteration(iteration)
    pending = 0
    completed = 0
    for status in list_case_statuses(runs_dir, evolution_id, normalized):
        if status["has_outcome"]:
            continue
        pending += 1
        case_id = status["case_id"]
        case_input = _read_case_input(_input_path(runs_dir, evolution_id, normalized, case_id))
        if runner and not verify_only:
            env = _case_env(evolution_id, normalized, case_id, case_input["prompt"])
            result = subprocess.run(runner, shell=True, cwd=str(repo_root), env=env)
            if result.returncode != 0:
                print("runner failed for %s (exit=%d)" % (case_id, result.returncode), file=sys.stderr)
                continue
        if isinstance(case_input.get("verify"), dict):
            verify_and_record(
                runs_dir,
                repo_root,
                evolution_id=evolution_id,
                iteration=normalized,
                case_id=case_id,
            )
            completed += 1
        else:
            print("skip %s: no verify block and no outcome" % case_id, file=sys.stderr)
    print("pending=%d completed=%d" % (pending, completed))
    return 0 if pending == completed else 2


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
    records: list[dict[str, Any]] = []
    for case in cases_for_split(dataset, split):
        case_id = str(case["id"])
        case_dir = case_trace_dir(runs_dir, evolution_id, normalized, case_id)
        outcome_file = case_dir / "outcome.json"
        trace_file = case_dir / "trace.jsonl"
        if not outcome_file.is_file():
            raise ValueError("missing outcome for case: %s" % case_id)
        outcome = _load_json(outcome_file)
        evidence_path = trace_file if trace_file.is_file() else outcome_file
        if result_dir is not None:
            evidence = os.path.relpath(evidence_path, start=result_dir)
        else:
            evidence = os.path.relpath(evidence_path, start=runs_dir)
        records.append(
            {
                "case_id": case_id,
                "success": bool(outcome.get("success")),
                "critical_errors": 0 if outcome.get("success") else 1,
                "tool_calls": count_tool_calls(trace_file),
                "tokens": 0,
                "duration_seconds": 0,
                "evidence": evidence,
            }
        )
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
                skill_version=args.skill_version,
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
            ):
                print("export %s=%s" % (key, json.dumps(env[key])))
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
                verify_only=args.verify_only,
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
            args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            print(str(args.output))
            return 0
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    raise _invalid("unsupported command: %s" % args.command)


if __name__ == "__main__":
    raise SystemExit(main())
