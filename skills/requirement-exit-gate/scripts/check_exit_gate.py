#!/usr/bin/env python3
"""需求准出综合机检。只跑既有校验与本地产物核对，不调用 MCP，不改文档。

用法:
  python3 check_exit_gate.py --project-dir <项目根> --req-num <需求编号>
      [--requirements <requirements.md>] [--understanding <understanding.md>]
      [--archive <归档文件>] [--baseline-version <基线 Version>] [--output <结果.json>]

退出码:
  0  outcome 为 READY 或 CONFIRM
  2  outcome 为 BLOCKED，或参数/文件不可用
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SPEC_SCRIPTS = HERE.parents[1] / "requirements-spec" / "scripts"
CHECK_UNDERSTANDING = SPEC_SCRIPTS / "check_understanding.py"
CHECK_REQUIREMENTS = SPEC_SCRIPTS / "check_requirements.py"
CHECK_TRACE = SPEC_SCRIPTS / "check_trace.py"
HEADER_FIELD = re.compile(r"^-\s*([^：:\n]+)[：:]\s*(.+?)\s*$", re.M)
ARCHIVE_NAME = re.compile(r"^.+-需求规格说明书-(?P<req>.+)-.+\.md$")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def header_value(text: str, key: str) -> str | None:
    for name, value in HEADER_FIELD.findall(text):
        if name.strip() == key:
            return value.strip()
    return None


def run_validator(script: Path, args: list[str]) -> tuple[int, str]:
    proc = subprocess.run(
        [sys.executable, str(script), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return proc.returncode, (proc.stdout + proc.stderr).strip()


def find_archive(project_dir: Path, req_num: str) -> list[Path]:
    root = project_dir / "docs" / "requirements"
    if not root.is_dir():
        return []
    hits = []
    for path in root.rglob("*.md"):
        match = ARCHIVE_NAME.match(path.name)
        if match and match.group("req") == req_num:
            hits.append(path)
    return sorted(hits)


def check(
    project_dir: Path,
    req_num: str,
    *,
    requirements: Path | None = None,
    understanding: Path | None = None,
    archive: Path | None = None,
    baseline_version: str | None = None,
) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    checks: list[dict] = []
    work = project_dir / ".aegis" / "work" / req_num
    req_path = (requirements or (work / "requirements.md")).resolve()
    und_path = (understanding or (work / "understanding.md")).resolve()

    result = {
        "outcome": "BLOCKED",
        "requirement_number": req_num,
        "requirements_path": str(req_path),
        "understanding_path": str(und_path),
        "archive_path": None,
        "sha256": None,
        "errors": errors,
        "warnings": warnings,
        "checks": checks,
    }

    if not req_num.strip():
        errors.append("REQ_NUM_MISSING")
        return result
    if not req_path.is_file():
        errors.append("REQUIREMENTS_MISSING")
    if not und_path.is_file():
        errors.append("UNDERSTANDING_MISSING")
    if errors:
        return result

    req_text = req_path.read_text(encoding="utf-8")
    header_req = header_value(req_text, "需求编号")
    if header_req != req_num:
        errors.append("REQUIREMENT_NUMBER_MISMATCH")
    target_version = header_value(req_text, "目标版本")
    if baseline_version and target_version != baseline_version:
        errors.append("BASELINE_VERSION_MISMATCH")

    validators = [
        ("check_understanding", CHECK_UNDERSTANDING, [str(und_path), "--root", str(project_dir)]),
        ("check_requirements_exit_gate", CHECK_REQUIREMENTS, ["--exit-gate", str(req_path)]),
        ("check_trace", CHECK_TRACE, [str(req_path), str(und_path)]),
    ]
    default_adopted = []
    for name, script, args in validators:
        if not script.is_file():
            errors.append(f"{name.upper()}_SCRIPT_MISSING")
            continue
        code, output = run_validator(script, args)
        checks.append({"name": name, "exit_code": code, "output": output})
        if code != 0:
            errors.append(f"{name.upper()}_FAILED")
        if name == "check_requirements_exit_gate":
            default_adopted = [line for line in output.splitlines() if line.startswith("DEFAULT_ADOPTED ")]

    digest = sha256_file(req_path)
    result["sha256"] = digest

    archive_path = archive.resolve() if archive else None
    if archive_path is None:
        hits = find_archive(project_dir, req_num)
        if len(hits) > 1:
            errors.append("ARCHIVE_AMBIGUOUS")
        elif len(hits) == 1:
            archive_path = hits[0]
        else:
            errors.append("ARCHIVE_MISSING")
    elif not archive_path.is_file():
        errors.append("ARCHIVE_MISSING")
        archive_path = None

    if archive_path is not None:
        result["archive_path"] = str(archive_path)
        if sha256_file(archive_path) != digest:
            errors.append("ARCHIVE_SHA_MISMATCH")

    if default_adopted and not errors:
        warnings.extend(default_adopted)

    if errors:
        result["outcome"] = "BLOCKED"
    elif warnings:
        result["outcome"] = "CONFIRM"
    else:
        result["outcome"] = "READY"
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-dir", type=Path, default=Path.cwd())
    parser.add_argument("--req-num", required=True)
    parser.add_argument("--requirements", type=Path)
    parser.add_argument("--understanding", type=Path)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--baseline-version")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        result = check(
            args.project_dir.resolve(),
            args.req_num,
            requirements=args.requirements,
            understanding=args.understanding,
            archive=args.archive,
            baseline_version=args.baseline_version,
        )
    except (OSError, UnicodeDecodeError) as exc:
        result = {"outcome": "BLOCKED", "errors": ["INPUT_UNREADABLE"], "message": str(exc)}
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        temporary = args.output.with_name(f"{args.output.name}.{os.getpid()}.tmp")
        temporary.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        temporary.replace(args.output)
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result.get("outcome") in {"READY", "CONFIRM"} else 2


if __name__ == "__main__":
    sys.exit(main())
