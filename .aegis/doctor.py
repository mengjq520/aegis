#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Validate Aegis source assets.

This repository is the architecture-level source of the framework. The
`.claude/` runtime directory belongs to target projects after installation and
is not required in this source repository.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "skills" / "install-manifest.json"

COMMANDS = [
    "do-today",
    "do-task",
    "fetch-tasks",
    "decompose-task",
    "create-feature",
    "code-review",
    "architecture-review",
    "submit-task",
    "git-commit",
    "add-agent",
    "add-skill",
    "sync-hooks",
    "validate-assets",
    "hotfix",
    "memory-search",
    "add-pattern",
]

WORKFLOW_SCRIPTS = [
    "aegis-code-review",
    "aegis-architecture-review",
    "aegis-validate-assets",
    "aegis-sync-hooks",
    "aegis-do-task",
    "aegis-memory",
    "aegis-add-pattern",
]

HOOKS = [
    "session-start.sh",
    "session-compact-restore.sh",
    "pre-commit-task.sh",
    "pre-tool-bash-guard.sh",
    "pre-plan-write-guard.sh",
    "xml-write-guard.sh",
    "post-tool-write-reminder.sh",
    "stop-notify.sh",
]


def check(path: Path, errors: list[str], label: str | None = None) -> None:
    if not path.exists():
        errors.append(f"missing {label or path.relative_to(ROOT)}")


def check_utf8(path: Path, warnings: list[str], label: str | None = None) -> None:
    if not path.exists():
        return
    try:
        path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        warnings.append(f"encoding error: {label or path.relative_to(ROOT)}")


def check_settings(errors: list[str]) -> None:
    settings_path = ROOT / "settings.json"
    if not settings_path.exists():
        return

    settings = json.loads(settings_path.read_text(encoding="utf-8"))
    hooks = settings.get("hooks", {})
    if not isinstance(hooks, dict):
        errors.append("settings.json hooks must be an object")
        return

    for event_name, entries in hooks.items():
        if not isinstance(entries, list):
            errors.append(f"settings.json hooks.{event_name} must be an array")
            continue

        for index, entry in enumerate(entries):
            if not isinstance(entry, dict):
                errors.append(f"settings.json hooks.{event_name}[{index}] must be an object")
                continue

            hook_list = entry.get("hooks")
            if not isinstance(hook_list, list) or not hook_list:
                errors.append(f"settings.json hooks.{event_name}[{index}].hooks must be a non-empty array")
                continue

            for hook_index, hook in enumerate(hook_list):
                if not isinstance(hook, dict):
                    errors.append(
                        f"settings.json hooks.{event_name}[{index}].hooks[{hook_index}] must be an object"
                    )
                    continue
                if hook.get("type") == "command" and not hook.get("command"):
                    errors.append(
                        f"settings.json hooks.{event_name}[{index}].hooks[{hook_index}] missing command"
                    )

    status_line = settings.get("statusLine")
    if status_line is not None:
        if not isinstance(status_line, dict):
            errors.append("settings.json statusLine must be an object")
        elif status_line.get("type") != "command" or not status_line.get("command"):
            errors.append("settings.json statusLine must include type=command and command")


def main() -> int:
    errors: list[str] = []
    warnings: list[str] = []

    for name in COMMANDS:
        check(ROOT / "workflows" / f"{name}.yml", errors)
        check_utf8(ROOT / "workflows" / f"{name}.yml", warnings)

    for name in WORKFLOW_SCRIPTS:
        check(ROOT / "workflows" / f"{name}.js", errors)
        check_utf8(ROOT / "workflows" / f"{name}.js", warnings)

    for name in HOOKS:
        check(ROOT / "hooks" / name, errors)
        check_utf8(ROOT / "hooks" / name, warnings)

    check(ROOT / "settings.json", errors)
    check_settings(errors)
    check(ROOT / ".mcp.json", errors)
    check(ROOT / ".aegis" / "templates" / "claude.md", errors)
    check(ROOT / ".aegis" / "templates" / "statusline", errors)
    check(ROOT / ".aegis" / "templates" / "run-record.md", errors)
    check(ROOT / "workflows" / "risk-policy.yml", errors)

    for directory, suffix in [
        ("agents", ".md"),
        ("rules", ".md"),
        ("output-styles", ".md"),
    ]:
        src = ROOT / directory
        check(src, errors)
        if src.exists():
            files = [p for p in src.glob(f"*{suffix}") if p.name != "README.md"]
            if not files:
                warnings.append(f"{directory}/ has no {suffix} assets")
            for item in files:
                check_utf8(item, warnings)

    if MANIFEST.exists():
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        for name in manifest.get("core", []):
            check(ROOT / "skills" / name / "SKILL.md", errors, f"skills/{name}/SKILL.md")
    else:
        errors.append("missing skills/install-manifest.json")

    memory_dir = ROOT / ".aegis" / "memory"
    if memory_dir.exists():
        for name in ["lessons.md", "patterns-index.md"]:
            check(memory_dir / name, warnings, f".aegis/memory/{name}")

    for error in errors:
        print(f"FAIL {error}")
    for warning in warnings:
        print(f"WARN {warning}")

    if errors:
        print(f"Doctor failed: {len(errors)} error(s), {len(warnings)} warning(s)")
        return 1

    print(f"Doctor passed with {len(warnings)} warning(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
