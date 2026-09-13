#!/usr/bin/env python3
"""Pre-commit executable verification gate for business repositories."""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import subprocess
import sys
import time
from pathlib import Path

BUSINESS_GLOBS = (
    "src/main/**",
    "src/test/**",
    "**/*.java",
    "**/*.kt",
    "**/*.scala",
    "**/*.xml",
    "**/*.sql",
    "**/*.vue",
    "**/*.ts",
    "**/*.tsx",
    "**/*.py",
)
FRAMEWORK_PREFIXES = (
    ".claude/",
    "hooks/",
    "skills/",
    "workflows/",
    "rules/",
    "commands/",
    "agents/",
    "maintainer/",
    "docs/",
    ".aegis/templates/",
    "AEGIS.md",
    "AGENTS.md",
)

VERIFY_EXEC_TAG = "[verify-exec]"


def parse_section(text: str, heading: str) -> str:
    lines: list[str] = []
    capturing = False
    for line in text.splitlines():
        if line.startswith("## "):
            if capturing:
                break
            if line.strip() == heading:
                capturing = True
            continue
        if capturing:
            lines.append(line)
    return "\n".join(lines)


def verification_skipped(text: str) -> bool:
    if re.search(r"\|\s*verification_skipped\s*\|\s*yes\s*\|", text, re.I):
        return True
    return bool(re.search(r"verification_skipped\s*\|\s*yes", text, re.I))


def verify_profile(text: str) -> str:
    contract = parse_section(text, "## 变更契约")
    for line in contract.splitlines():
        match = re.search(r"验证 Profile[^|\n]*\|\s*(\w+)", line, re.I)
        if match:
            return match.group(1).lower()
    return "standard"


def staged_files(repo_root: Path) -> list[str]:
    proc = subprocess.run(
        ["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return []
    return [line.strip() for line in proc.stdout.splitlines() if line.strip()]


def is_business_path(path: str) -> bool:
    normalized = path.replace("\\", "/")
    for prefix in FRAMEWORK_PREFIXES:
        if normalized.startswith(prefix) or normalized == prefix.rstrip("/"):
            return False
    if normalized.endswith((".md", ".yml", ".json", ".sh")) and (
        normalized.startswith(("hooks/", "skills/", "workflows/", "maintainer/", ".claude/"))
        or normalized.startswith("docs/")
        or normalized in ("AEGIS.md", "AGENTS.md", ".gitlab-ci.yml")
    ):
        return False
    return bool(
        re.search(
            r"(\.java|\.kt|\.scala|\.xml|\.sql|\.vue|\.tsx|\.ts|\.jsx|\.js|\.py)$",
            normalized,
            re.I,
        )
        or "/src/main/" in normalized
        or "/src/test/" in normalized
    )


def staged_business_files(repo_root: Path) -> list[str]:
    return [path for path in staged_files(repo_root) if is_business_path(path)]


def discover_plan(repo_root: Path, profile: str) -> list[tuple[str, list[str]]]:
    """Return ordered (label, argv) steps."""
    steps: list[tuple[str, list[str]]] = []
    pom = repo_root / "pom.xml"
    gradlew = repo_root / "gradlew"
    package_json = repo_root / "package.json"

    if pom.is_file():
        mvn = os.environ.get("AEGIS_MVN", "mvn")
        steps.append(("compile", [mvn, "-q", "-DskipTests", "compile"]))
        if profile == "integration":
            if (repo_root / "pom.xml").read_text(encoding="utf-8", errors="ignore").find("maven-failsafe-plugin") >= 0:
                steps.append(("integration-test", [mvn, "-q", "verify", "-DskipUnitTests=true"]))
            else:
                steps.append(("test", [mvn, "-q", "test"]))
        else:
            steps.append(("unit-test", [mvn, "-q", "test"]))
        return steps

    if gradlew.is_file() and os.access(gradlew, os.X_OK):
        if profile == "integration":
            steps.append(("integration-test", ["./gradlew", "-q", "integrationTest"]))
        steps.append(("compile", ["./gradlew", "-q", "classes"]))
        steps.append(("unit-test", ["./gradlew", "-q", "test"]))
        return steps

    if package_json.is_file():
        text = package_json.read_text(encoding="utf-8", errors="ignore")
        if '"test"' in text:
            npm = os.environ.get("AEGIS_NPM", "npm")
            steps.append(("npm-test", [npm, "test", "--if-present"]))
        return steps

    if (repo_root / "pyproject.toml").is_file() or (repo_root / "setup.py").is_file():
        steps.append(("pytest", [sys.executable, "-m", "pytest", "-q"]))
    return steps


def run_step(argv: list[str], repo_root: Path, timeout: int) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            argv,
            cwd=repo_root,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return 124, f"timeout after {timeout}s: {' '.join(argv)}"
    output = (proc.stdout or "") + (proc.stderr or "")
    tail = output[-4000:] if len(output) > 4000 else output
    return proc.returncode, tail.strip()


def staged_digest(paths: list[str]) -> str:
    payload = "\n".join(sorted(paths)).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()[:16]


def has_fresh_verify_exec(text: str, digest: str) -> bool:
    verify = parse_section(text, "## 验证记录")
    for line in verify.splitlines():
        if VERIFY_EXEC_TAG not in line:
            continue
        if f"digest={digest}" not in line:
            continue
        if re.search(r"\|\s*pass\s*\|", line, re.I):
            return True
    return False


def append_verify_exec_row(record_path: Path, digest: str, label: str, argv: list[str], code: int, snippet: str) -> None:
    text = record_path.read_text(encoding="utf-8")
    cmd = " ".join(argv)
    result = "pass" if code == 0 else "fail"
    note = (
        f"{VERIFY_EXEC_TAG} digest={digest} step={label} exit={code} "
        f"ts={int(time.time())} | {snippet[:500].replace(chr(10), ' ')}"
    )
    row = f"| {cmd} | {result} | {note} |"
    marker = "## 验证记录"
    idx = text.find(marker)
    if idx < 0:
        return
    after = text[idx + len(marker) :]
    next_heading = re.search(r"\n## ", after)
    section = after[: next_heading.start()] if next_heading else after
    if VERIFY_EXEC_TAG in section and f"digest={digest}" in section:
        return
    lines = section.splitlines()
    insert_at = 0
    for i, line in enumerate(lines):
        if line.strip().startswith("|") and "---" in line:
            insert_at = i + 1
            break
    if insert_at == 0:
        lines = ["", "| 命令/方式 | 结果 | 说明 |", "| --- | --- | --- |", row]
    else:
        lines.insert(insert_at, row)
    new_section = "\n".join(lines)
    if next_heading:
        new_text = text[: idx + len(marker)] + new_section + after[next_heading.start() :]
    else:
        new_text = text[: idx + len(marker)] + new_section
    record_path.write_text(new_text, encoding="utf-8")


def gate(record_path: Path, repo_root: Path) -> tuple[int, str]:
    if os.environ.get("AEGIS_VERIFY_EXEC", "1") in ("0", "skip", "off"):
        return 0, "skipped (AEGIS_VERIFY_EXEC disabled)"

    if not record_path.is_file():
        return 0, "skipped (no run record)"

    text = record_path.read_text(encoding="utf-8")
    if verification_skipped(text):
        return 0, "skipped (verification_skipped=yes)"

    business = staged_business_files(repo_root)
    if not business:
        return 0, "skipped (no staged business files)"

    profile = verify_profile(text)
    steps = discover_plan(repo_root, profile)
    if not steps:
        return 0, "skipped (no build tool detected)"

    digest = staged_digest(business)
    if has_fresh_verify_exec(text, digest):
        return 0, f"skipped (fresh {VERIFY_EXEC_TAG} for staged digest)"

    timeout = int(os.environ.get("AEGIS_VERIFY_TIMEOUT", "180"))
    combined: list[str] = []
    for label, argv in steps:
        code, snippet = run_step(argv, repo_root, timeout)
        combined.append(f"{label}: exit={code}")
        append_verify_exec_row(record_path, digest, label, argv, code, snippet)
        if code != 0:
            msg = f"{label} failed ({' '.join(argv)}): {snippet[:800]}"
            return 1, msg
    return 0, "; ".join(combined)


def main() -> int:
    parser = argparse.ArgumentParser(description="Aegis executable verification gate")
    sub = parser.add_subparsers(dest="cmd", required=True)

    gate_parser = sub.add_parser("gate", help="Run verify-exec gate for pre-commit")
    gate_parser.add_argument("--record", required=True)
    gate_parser.add_argument("--repo-root", required=True)

    args = parser.parse_args()
    if args.cmd == "gate":
        code, message = gate(Path(args.record), Path(args.repo_root))
        if code == 0:
            print(message)
            return 0
        print(message, file=sys.stderr)
        return 1
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
