#!/usr/bin/env python3
"""Compare frozen Skill execution results using only the Python standard library.

The evaluator consumes a manifest and two result files.  It does not invoke a
model, execute a task, inspect the experience Wiki, publish a Skill, or roll
anything back.  A result is accepted only when the candidate has a success-rate
delta strictly greater than ``min_success_delta``, has no more regressions than
``max_regressions``, and has zero candidate critical errors.  The output is an
evaluation report; ``publication_authorized`` is always false.

Input paths are ordinary JSON files.  Each result's ``evidence`` value is a
relative path resolved from that result file.  The referenced file must exist,
be non-empty, and is hashed into the report.  Evidence may not point back at
the manifest or either result file, which prevents a result file from serving
as its own proof.

Exit codes for ``compare`` are:

* 0: valid comparison and ``decision`` is ``Accepted``;
* 1: valid comparison and ``decision`` is ``Rejected``;
* 2: invalid command line, JSON, schema, paths, or output destination.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import sys
from fractions import Fraction
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Set, Tuple


SCHEMA_VERSION = 1
MANIFEST_SPLITS = {"train", "validation", "holdout"}
RESULT_SPLITS = {"validation", "holdout"}
SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")


class InvalidInput(ValueError):
    """A user-correctable input or output contract violation."""


def _invalid(message: str) -> InvalidInput:
    return InvalidInput(message)


def _reject_json_constant(value: str) -> None:
    raise ValueError("non-finite JSON number %s is not allowed" % value)


def _object_no_duplicate_keys(pairs: List[Tuple[str, Any]]) -> Dict[str, Any]:
    result: Dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON object key %r" % key)
        result[key] = value
    return result


def _assert_finite_json(value: Any, where: str = "JSON") -> None:
    """Reject NaN/Infinity recursively, including values nested in metadata."""

    if isinstance(value, float) and not math.isfinite(value):
        raise _invalid("%s contains a non-finite number" % where)
    if isinstance(value, dict):
        for key, nested in value.items():
            _assert_finite_json(nested, "%s.%s" % (where, key))
    elif isinstance(value, list):
        for index, nested in enumerate(value):
            _assert_finite_json(nested, "%s[%d]" % (where, index))


def _absolute_path(raw: str, label: str) -> Path:
    if not isinstance(raw, str) or not raw.strip():
        raise _invalid("%s path must be a non-empty string" % label)
    if "\x00" in raw:
        raise _invalid("%s path contains a NUL byte" % label)
    try:
        return Path(raw).expanduser().resolve(strict=False)
    except (OSError, RuntimeError, ValueError) as exc:
        raise _invalid("cannot resolve %s path: %s" % (label, exc)) from exc


def _read_json(path: Path, label: str) -> Tuple[Dict[str, Any], bytes]:
    if not path.is_file():
        raise _invalid("%s is not a regular file: %s" % (label, path))
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise _invalid("cannot read %s %s: %s" % (label, path, exc)) from exc
    try:
        value = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_object_no_duplicate_keys,
            parse_constant=_reject_json_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise _invalid("invalid %s JSON in %s: %s" % (label, path, exc)) from exc
    if not isinstance(value, dict):
        raise _invalid("%s must contain a JSON object" % label)
    _assert_finite_json(value, label)
    return value, raw


def _require_schema(value: Mapping[str, Any], label: str) -> None:
    schema = value.get("schema_version")
    if type(schema) is not int or schema != SCHEMA_VERSION:
        raise _invalid("%s.schema_version must be integer %d" % (label, SCHEMA_VERSION))


def _require_nonempty_string(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise _invalid("%s must be a non-empty string" % field)
    return value


def _require_nonnegative_int(value: Any, field: str) -> int:
    if type(value) is not int or value < 0:
        raise _invalid("%s must be an integer >= 0" % field)
    return value


def _require_nonnegative_number(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise _invalid("%s must be a finite number >= 0" % field)
    try:
        number = float(value)
    except (OverflowError, ValueError) as exc:
        raise _invalid("%s must be a finite number >= 0" % field) from exc
    if not math.isfinite(number) or number < 0:
        raise _invalid("%s must be a finite number >= 0" % field)
    return number


def _metadata(value: Any, field: str) -> Any:
    """Validate metadata without constraining documented string/object forms.

    ``model`` is checked as a string by the result validator.  Environment and
    budget are intentionally allowed to be either strings or structured JSON
    values so a caller can use a frozen profile name or a machine-readable
    profile.  Null is not a useful frozen identity and is rejected.
    """

    if not (
        (isinstance(value, str) and bool(value.strip()))
        or (isinstance(value, dict) and bool(value))
    ):
        raise _invalid("%s must be a non-empty string or object" % field)
    _assert_finite_json(value, field)
    return value


def _same_path(left: Path, right: Path) -> bool:
    left_resolved = left.resolve(strict=False)
    right_resolved = right.resolve(strict=False)
    if left_resolved == right_resolved:
        return True
    try:
        if left_resolved.exists() and right_resolved.exists():
            return os.path.samefile(left_resolved, right_resolved)
    except OSError:
        pass
    return False


def _sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _sha256_file(path: Path) -> Tuple[str, int]:
    if not path.is_file():
        raise _invalid("evidence must be a non-empty regular file: %s" % path)
    try:
        raw = path.read_bytes()
        size = path.stat().st_size
    except OSError as exc:
        raise _invalid("cannot read evidence %s: %s" % (path, exc)) from exc
    if size <= 0:
        raise _invalid("evidence must be a non-empty regular file: %s" % path)
    return _sha256_bytes(raw), size


def _evidence_file(
    raw_value: Any,
    result_path: Path,
    input_paths: Sequence[Path],
    field: str,
) -> Tuple[str, Path, str, int]:
    evidence = _require_nonempty_string(raw_value, field)
    try:
        evidence_relative = Path(evidence)
    except (TypeError, ValueError) as exc:
        raise _invalid("%s is not a valid relative path" % field) from exc
    if evidence_relative.is_absolute():
        raise _invalid("%s must be relative to its result file" % field)
    if "\x00" in evidence:
        raise _invalid("%s contains a NUL byte" % field)
    try:
        path = (result_path.parent / evidence_relative).resolve(strict=False)
    except (OSError, RuntimeError, ValueError) as exc:
        raise _invalid("cannot resolve %s: %s" % (field, exc)) from exc
    if any(_same_path(path, input_path) for input_path in input_paths):
        raise _invalid("%s cannot reference the manifest or a result file" % field)
    digest, size = _sha256_file(path)
    return evidence, path, digest, size


def _validate_hash(value: Any, field: str) -> str:
    if not isinstance(value, str) or not SHA256_RE.fullmatch(value):
        raise _invalid("%s must be a 64-character hexadecimal SHA-256" % field)
    return value.lower()


def _canonical_json(value: Any) -> str:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )


def _metadata_equal(left: Any, right: Any) -> bool:
    return _canonical_json(left) == _canonical_json(right)


def _validate_manifest(value: Mapping[str, Any]) -> Dict[str, Any]:
    label = "manifest"
    _require_schema(value, label)
    dataset_id = _require_nonempty_string(value.get("dataset_id"), "manifest.dataset_id")
    dataset_version = _require_nonempty_string(
        value.get("dataset_version"), "manifest.dataset_version"
    )
    target = _require_nonempty_string(value.get("target"), "manifest.target")

    cases = value.get("cases")
    if not isinstance(cases, list) or not cases:
        raise _invalid("manifest.cases must be a non-empty array")
    seen: Set[str] = set()
    by_split: Dict[str, List[str]] = {split: [] for split in MANIFEST_SPLITS}
    for index, case in enumerate(cases):
        field = "manifest.cases[%d]" % index
        if not isinstance(case, dict):
            raise _invalid("%s must be a JSON object" % field)
        case_id = _require_nonempty_string(case.get("id"), "%s.id" % field)
        split = case.get("split")
        if not isinstance(split, str) or split not in MANIFEST_SPLITS:
            raise _invalid("%s.split must be train, validation, or holdout" % field)
        if case_id in seen:
            raise _invalid("duplicate case id across manifest splits: %s" % case_id)
        seen.add(case_id)
        by_split[split].append(case_id)

    missing_splits = [split for split in ("train", "validation", "holdout") if not by_split[split]]
    if missing_splits:
        raise _invalid("manifest must have non-empty train, validation, and holdout splits")

    min_success_delta = value.get("min_success_delta", 0)
    if isinstance(min_success_delta, bool) or not isinstance(min_success_delta, (int, float)):
        raise _invalid("manifest.min_success_delta must be a finite number from 0 to 1")
    try:
        min_success_delta = float(min_success_delta)
    except (OverflowError, ValueError) as exc:
        raise _invalid("manifest.min_success_delta must be a finite number from 0 to 1") from exc
    if not math.isfinite(min_success_delta) or not 0 <= min_success_delta <= 1:
        raise _invalid("manifest.min_success_delta must be a finite number from 0 to 1")

    max_regressions = value.get("max_regressions", 0)
    if type(max_regressions) is not int or max_regressions < 0:
        raise _invalid("manifest.max_regressions must be an integer >= 0")

    return {
        "dataset_id": dataset_id,
        "dataset_version": dataset_version,
        "target": target,
        "cases": by_split,
        "min_success_delta": min_success_delta,
        "min_success_delta_fraction": Fraction(str(min_success_delta)),
        "max_regressions": max_regressions,
    }


def _validate_record(
    record: Any,
    index: int,
    result_path: Path,
    input_paths: Sequence[Path],
) -> Dict[str, Any]:
    field = "result.records[%d]" % index
    if not isinstance(record, dict):
        raise _invalid("%s must be a JSON object" % field)
    case_id = _require_nonempty_string(record.get("case_id"), "%s.case_id" % field)
    success = record.get("success")
    if type(success) is not bool:
        raise _invalid("%s.success must be a JSON boolean" % field)
    critical_errors = _require_nonnegative_int(
        record.get("critical_errors"), "%s.critical_errors" % field
    )
    costs = {}
    for name in ("tool_calls", "tokens", "duration_seconds"):
        if name not in record:
            raise _invalid("%s.%s is required; use null for unmeasured cost" % (field, name))
        value = record[name]
        validate = _require_nonnegative_number if name == "duration_seconds" else _require_nonnegative_int
        costs[name] = None if value is None else validate(value, "%s.%s" % (field, name))
    tool_calls, tokens, duration_seconds = (costs[name] for name in ("tool_calls", "tokens", "duration_seconds"))
    evidence, evidence_path, evidence_hash, evidence_size = _evidence_file(
        record.get("evidence"),
        result_path,
        input_paths,
        "%s.evidence" % field,
    )
    trace_status = record.get("trace_status", "unspecified")
    if trace_status not in ("present", "missing", "unspecified"):
        raise _invalid("%s.trace_status is invalid" % field)
    declared_hash = None
    if "evidence_sha256" in record:
        declared_hash = _validate_hash(record["evidence_sha256"], "%s.evidence_sha256" % field)
        if declared_hash != evidence_hash:
            raise _invalid("%s.evidence_sha256 does not match evidence" % field)
    return {
        "case_id": case_id,
        "success": success,
        "critical_errors": critical_errors,
        "tool_calls": tool_calls,
        "tokens": tokens,
        "duration_seconds": duration_seconds,
        "evidence": evidence,
        "evidence_path": evidence_path,
        "evidence_sha256": evidence_hash,
        "evidence_size": evidence_size,
        "trace_status": trace_status,
    }


def _validate_result(
    value: Mapping[str, Any],
    label: str,
    result_path: Path,
    manifest: Mapping[str, Any],
    input_paths: Sequence[Path],
) -> Dict[str, Any]:
    _require_schema(value, label)
    target = _require_nonempty_string(value.get("target"), "%s.target" % label)
    skill_version = _require_nonempty_string(
        value.get("skill_version"), "%s.skill_version" % label
    )
    model = _require_nonempty_string(value.get("model"), "%s.model" % label)
    environment = _metadata(value.get("environment"), "%s.environment" % label)
    budget = _metadata(value.get("budget"), "%s.budget" % label)
    dataset_id = _require_nonempty_string(value.get("dataset_id"), "%s.dataset_id" % label)
    dataset_version = _require_nonempty_string(
        value.get("dataset_version"), "%s.dataset_version" % label
    )
    split = value.get("split")
    if not isinstance(split, str) or split not in RESULT_SPLITS:
        raise _invalid("%s.split must be validation or holdout" % label)
    records = value.get("records")
    if not isinstance(records, list):
        raise _invalid("%s.records must be an array" % label)

    parsed_records: List[Dict[str, Any]] = []
    seen: Set[str] = set()
    for index, record in enumerate(records):
        parsed = _validate_record(record, index, result_path, input_paths)
        case_id = parsed["case_id"]
        if case_id in seen:
            raise _invalid("duplicate case id in %s.records: %s" % (label, case_id))
        seen.add(case_id)
        parsed_records.append(parsed)

    expected = set(manifest["cases"][split])
    if seen != expected:
        missing = sorted(expected - seen)
        extra = sorted(seen - expected)
        details = []
        if missing:
            details.append("missing=%s" % ",".join(missing))
        if extra:
            details.append("extra=%s" % ",".join(extra))
        raise _invalid("%s.records must exactly cover %s split (%s)" % (label, split, "; ".join(details)))

    provenance = value.get("provenance", {})
    if not isinstance(provenance, dict):
        raise _invalid("%s.provenance must be an object" % label)
    skill_hash = provenance.get("skill_sha256")
    if skill_hash is not None:
        skill_hash = _validate_hash(skill_hash, "%s.provenance.skill_sha256" % label)
    mismatch = bool(value.get("identity_mismatch"))
    observed = value.get("observed_model")
    if isinstance(observed, str) and observed.strip() and observed != model:
        mismatch = True
    if any(isinstance(record, dict) and record.get("identity_mismatch") for record in records):
        mismatch = True
    return {
        "skill_sha256": skill_hash,
        "target": target,
        "skill_version": skill_version,
        "model": model,
        "environment": environment,
        "budget": budget,
        "dataset_id": dataset_id,
        "dataset_version": dataset_version,
        "split": split,
        "identity_mismatch": mismatch,
        "records": parsed_records,
        "record_by_case": {record["case_id"]: record for record in parsed_records},
    }


def _assert_compatible(
    manifest: Mapping[str, Any], baseline: Mapping[str, Any], candidate: Mapping[str, Any]
) -> None:
    if baseline["target"] != manifest["target"] or candidate["target"] != manifest["target"]:
        raise _invalid("result target must match manifest.target")
    for field in ("dataset_id", "dataset_version"):
        if baseline[field] != manifest[field] or candidate[field] != manifest[field]:
            raise _invalid("result %s must match manifest" % field)
    if baseline["split"] != candidate["split"]:
        raise _invalid("baseline and candidate split must match")
    if baseline["model"] != candidate["model"]:
        raise _invalid("baseline and candidate model must match")
    if baseline.get("identity_mismatch") or candidate.get("identity_mismatch"):
        raise _invalid("observed model differs from requested; cannot treat as same-condition")
    for field in ("environment", "budget"):
        if not _metadata_equal(baseline[field], candidate[field]):
            raise _invalid("baseline and candidate %s must match" % field)
    if baseline.get("skill_sha256") and baseline["skill_sha256"] == candidate.get("skill_sha256"):
        raise _invalid("baseline and candidate Skill content hashes are identical")
    if baseline["skill_version"] == candidate["skill_version"]:
        raise _invalid("baseline and candidate skill_version must differ")


def _aggregate(records: Iterable[Mapping[str, Any]]) -> Dict[str, Any]:
    records_list = list(records)
    success_count = sum(record["success"] for record in records_list)
    costs = {}
    for key in ("tool_calls", "tokens", "duration_seconds"):
        values = [record[key] for record in records_list]
        costs[key] = None if any(value is None for value in values) else sum(values)
        if key == "duration_seconds" and costs[key] is not None and not math.isfinite(costs[key]):
            raise _invalid("aggregate duration_seconds must be finite")
    return {
        "cases": len(records_list), "successes": success_count,
        "success_rate": success_count / len(records_list),
        "critical_errors": sum(record["critical_errors"] for record in records_list),
        **costs,
    }


def _cost_delta(candidate: Mapping[str, Any], baseline: Mapping[str, Any]) -> Dict[str, Any]:
    return {key: None if candidate[key] is None or baseline[key] is None else candidate[key] - baseline[key]
            for key in ("tool_calls", "tokens", "duration_seconds")}


def _comparison_report(
    manifest: Mapping[str, Any],
    baseline: Mapping[str, Any],
    candidate: Mapping[str, Any],
    input_hashes: Mapping[str, str],
) -> Dict[str, Any]:
    split = baseline["split"]
    baseline_aggregate = _aggregate(baseline["records"])
    candidate_aggregate = _aggregate(candidate["records"])
    # Compare counts exactly: 4/10 - 3/10 equals 0.1, never more than 0.1.
    exact_delta = Fraction(
        candidate_aggregate["successes"] - baseline_aggregate["successes"],
        baseline_aggregate["cases"],
    )
    success_delta = float(exact_delta)

    per_case: List[Dict[str, Any]] = []
    regressions: List[Dict[str, Any]] = []
    for case_id in manifest["cases"][split]:
        base = baseline["record_by_case"][case_id]
        cand = candidate["record_by_case"][case_id]
        regression = bool(base["success"] and not cand["success"])
        improvement = bool(not base["success"] and cand["success"])
        comparison = {
            "case_id": case_id,
            "baseline": {
                "success": base["success"],
                "critical_errors": base["critical_errors"],
                "tool_calls": base["tool_calls"],
                "tokens": base["tokens"],
                "duration_seconds": base["duration_seconds"],
                "evidence": base["evidence"],
                "evidence_sha256": base["evidence_sha256"],
                "trace_status": base["trace_status"],
            },
            "candidate": {
                "success": cand["success"],
                "critical_errors": cand["critical_errors"],
                "tool_calls": cand["tool_calls"],
                "tokens": cand["tokens"],
                "duration_seconds": cand["duration_seconds"],
                "evidence": cand["evidence"],
                "evidence_sha256": cand["evidence_sha256"],
                "trace_status": cand["trace_status"],
            },
            "regression": regression,
            "improvement": improvement,
        }
        per_case.append(comparison)
        if regression:
            regressions.append(comparison)

    min_success_delta = manifest["min_success_delta"]
    max_regressions = manifest["max_regressions"]
    criteria = {
        "strict_success_improvement": exact_delta > 0,
        "success_delta_strictly_above_minimum": exact_delta > manifest["min_success_delta_fraction"],
        "regressions_within_limit": len(regressions) <= max_regressions,
        "candidate_critical_errors_zero": candidate_aggregate["critical_errors"] == 0,
    }
    accepted = all(criteria.values())

    return {
        "schema_version": SCHEMA_VERSION,
        "target": manifest["target"],
        "dataset": {
            "id": manifest["dataset_id"],
            "version": manifest["dataset_version"],
        },
        "split": split,
        "skill_content_sha256": {"baseline": baseline.get("skill_sha256"), "candidate": candidate.get("skill_sha256")},
        "skill_versions": {
            "baseline": baseline["skill_version"],
            "candidate": candidate["skill_version"],
        },
        "execution": {
            "model": baseline["model"],
            "environment": baseline["environment"],
            "budget": baseline["budget"],
        },
        "input_sha256": dict(input_hashes),
        "trace_coverage": {
            label: {status: sum(record["trace_status"] == status for record in result["records"])
                    for status in ("present", "missing", "unspecified")}
            for label, result in (("baseline", baseline), ("candidate", candidate))
        },
        "thresholds": {
            "min_success_delta": min_success_delta,
            "max_regressions": max_regressions,
        },
        "success_rate": {
            "baseline": baseline_aggregate["success_rate"],
            "candidate": candidate_aggregate["success_rate"],
            "delta": success_delta,
            "baseline_successes": baseline_aggregate["successes"],
            "candidate_successes": candidate_aggregate["successes"],
            "cases": baseline_aggregate["cases"],
        },
        "regressions": regressions,
        "regression_count": len(regressions),
        "per_case": per_case,
        "cost": {
            "complete": all(baseline_aggregate[k] is not None and candidate_aggregate[k] is not None
                            for k in ("tool_calls", "tokens", "duration_seconds")),
            "baseline": {
                "tool_calls": baseline_aggregate["tool_calls"],
                "tokens": baseline_aggregate["tokens"],
                "duration_seconds": baseline_aggregate["duration_seconds"],
            },
            "candidate": {
                "tool_calls": candidate_aggregate["tool_calls"],
                "tokens": candidate_aggregate["tokens"],
                "duration_seconds": candidate_aggregate["duration_seconds"],
            },
            "delta": _cost_delta(candidate_aggregate, baseline_aggregate),
        },
        "critical_errors": {
            "baseline": baseline_aggregate["critical_errors"],
            "candidate": candidate_aggregate["critical_errors"],
        },
        "criteria": criteria,
        "decision": "Accepted" if accepted else "Rejected",
        "verdict": "evaluation_only" if split == "holdout" else "validation",
        "publication_authorized": False,
        "publication_note": (
            "This report records an evaluation decision only and never grants "
            "automatic publication or release permission."
        ),
    }


def _ensure_output_destination(output_path: Path, protected_paths: Sequence[Path]) -> None:
    # Existing reports are immutable audit artifacts.  The evaluator never
    # overwrites one, even when it is not one of the input files.
    if os.path.lexists(str(output_path)):
        raise _invalid("output path already exists; choose a new report path: %s" % output_path)
    if any(_same_path(output_path, protected) for protected in protected_paths):
        raise _invalid("output path must not overwrite an input or evidence file")
    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise _invalid("cannot create output directory %s: %s" % (output_path.parent, exc)) from exc


def _write_report(output_path: Path, report: Mapping[str, Any]) -> None:
    try:
        # Validate serialization before creating a file, so invalid output
        # cannot leave a partial report that resembles a successful evaluation.
        serialized = json.dumps(report, ensure_ascii=False, indent=2,
                                sort_keys=True, allow_nan=False) + "\n"
    except (ValueError, OverflowError) as exc:
        raise _invalid("report cannot be represented as finite JSON: %s" % exc) from exc
    try:
        # Exclusive creation preserves previous evaluation reports.
        with output_path.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(serialized)
    except FileExistsError as exc:
        raise _invalid("output path already exists; refusing to overwrite: %s" % output_path) from exc
    except OSError as exc:
        raise _invalid("cannot write output report %s: %s" % (output_path, exc)) from exc


def compare(args: argparse.Namespace) -> int:
    manifest_path = _absolute_path(args.manifest, "manifest")
    baseline_path = _absolute_path(args.baseline, "baseline")
    candidate_path = _absolute_path(args.candidate, "candidate")
    output_path = _absolute_path(args.output, "output")

    manifest_value, manifest_raw = _read_json(manifest_path, "manifest")
    baseline_value, baseline_raw = _read_json(baseline_path, "baseline result")
    candidate_value, candidate_raw = _read_json(candidate_path, "candidate result")
    manifest = _validate_manifest(manifest_value)

    protected_input_paths = (manifest_path, baseline_path, candidate_path)
    baseline = _validate_result(
        baseline_value, "baseline", baseline_path, manifest, protected_input_paths
    )
    candidate = _validate_result(
        candidate_value, "candidate", candidate_path, manifest, protected_input_paths
    )
    _assert_compatible(manifest, baseline, candidate)

    evidence_paths = [
        record["evidence_path"]
        for result in (baseline, candidate)
        for record in result["records"]
    ]
    _ensure_output_destination(output_path, [*protected_input_paths, *evidence_paths])
    report = _comparison_report(
        manifest,
        baseline,
        candidate,
        {
            "manifest": _sha256_bytes(manifest_raw),
            "baseline": _sha256_bytes(baseline_raw),
            "candidate": _sha256_bytes(candidate_raw),
        },
    )
    _write_report(output_path, report)
    return 0 if report["decision"] == "Accepted" else 1


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Compare paired, already-executed Skill results without model calls."
    )
    subparsers = parser.add_subparsers(dest="command")
    compare_parser = subparsers.add_parser("compare", help="compare baseline and candidate JSON results")
    compare_parser.add_argument("--manifest", required=True, help="manifest JSON path")
    compare_parser.add_argument("--baseline", required=True, help="baseline result JSON path")
    compare_parser.add_argument("--candidate", required=True, help="candidate result JSON path")
    compare_parser.add_argument("--output", required=True, help="new output report JSON path")
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = _parser()
    try:
        args = parser.parse_args(argv)
        if args.command != "compare":
            parser.error("a command is required (use: compare)")
        return compare(args)
    except InvalidInput as exc:
        print("aegis-skill-eval: invalid input: %s" % exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
