#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Deploy Aegis source assets into a target project's `.claude/` directory."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from collections.abc import Callable
from pathlib import Path

AEGIS_ROOT = Path(__file__).resolve().parents[1]
MANIFEST = AEGIS_ROOT / "skills" / "install-manifest.json"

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

LogFn = Callable[[str], None]


def log_print(message: str) -> None:
    print(message)


def command_description(name: str) -> str:
    workflow = AEGIS_ROOT / "workflows" / f"{name}.yml"
    if not workflow.exists():
        return "Aegis workflow command"
    for line in workflow.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("description:"):
            return line.split(":", 1)[1].strip() or "Aegis workflow command"
    return "Aegis workflow command"


def command_body(name: str) -> str:
    return f"""---
description: {command_description(name)}
argument-hint: [参数]
---

请按 `workflows/{name}.yml` 执行本命令。

执行时必须遵守目标项目根目录 `CLAUDE.md`、`.claude/rules/` 和 `.claude/claude.md` 中的约束。
"""


def copy_file(src: Path, dst: Path, dry_run: bool, force: bool, log: LogFn = log_print) -> bool:
    if not src.exists():
        log(f"  WARN source missing: {src.relative_to(AEGIS_ROOT)}")
        return False
    if dst.exists() and not force:
        log(f"  SKIP {dst} (already exists, use force to overwrite)")
        return False
    if not dry_run:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
    log(f"  {'[DRY]' if dry_run else 'COPY'} {src.relative_to(AEGIS_ROOT)} -> {dst}")
    return True


def prune_extra_files(dst: Path, allowed: set[Path], dry_run: bool, log: LogFn) -> None:
    """Remove files in a derived runtime directory that are not backed by source."""
    if not dst.exists():
        return
    for file in sorted([item for item in dst.rglob("*") if item.is_file()], reverse=True):
        rel = file.relative_to(dst)
        if rel in allowed:
            continue
        if dry_run:
            log(f"  [DRY] REMOVE derived extra {file}")
        else:
            file.unlink()
            log(f"  REMOVE derived extra {file}")
    if dry_run:
        return
    for directory in sorted([item for item in dst.rglob("*") if item.is_dir()], reverse=True):
        try:
            directory.rmdir()
        except OSError:
            pass


def copy_dir(src: Path, dst: Path, dry_run: bool, force: bool, log: LogFn = log_print) -> int:
    if not src.exists():
        log(f"  WARN source missing: {src.relative_to(AEGIS_ROOT)}")
        return 0
    if dst.exists() and not force:
        log(f"  SKIP {dst} (already exists, use force to overwrite)")
        return 0
    count = sum(1 for item in src.rglob("*") if item.is_file())
    if not dry_run:
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(src, dst)
    log(f"  {'[DRY]' if dry_run else 'COPY'} {src.relative_to(AEGIS_ROOT)}/ -> {dst}/ ({count} files)")
    return count


def copy_markdown_dir(src: Path, dst: Path, dry_run: bool, force: bool, log: LogFn) -> int:
    if not src.exists():
        log(f"  WARN source missing: {src.relative_to(AEGIS_ROOT)}")
        return 0
    if not dry_run:
        dst.mkdir(parents=True, exist_ok=True)
    count = 0
    allowed: set[Path] = set()
    for md in sorted(src.glob("*.md")):
        if md.name == "README.md":
            continue
        allowed.add(Path(md.name))
        if copy_file(md, dst / md.name, dry_run, force, log):
            count += 1
    prune_extra_files(dst, allowed, dry_run, log)
    return count


def sync_commands(target: Path, dry_run: bool, force: bool, log: LogFn) -> int:
    dst = target / ".claude" / "commands"
    if not dry_run:
        dst.mkdir(parents=True, exist_ok=True)
    count = 0
    allowed = {Path(f"{name}.md") for name in COMMANDS}
    for name in COMMANDS:
        file = dst / f"{name}.md"
        if not dry_run:
            file.write_text(command_body(name), encoding="utf-8", newline="\n")
        log(f"  {'[DRY]' if dry_run else 'WRITE'} {file}")
        count += 1
    prune_extra_files(dst, allowed, dry_run, log)
    return count


def sync_core_skills(target: Path, dry_run: bool, force: bool, log: LogFn) -> int:
    if not MANIFEST.exists():
        log("  WARN missing skills/install-manifest.json")
        return 0
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    count = 0
    core_names = manifest.get("core", [])
    for name in core_names:
        count += copy_dir(AEGIS_ROOT / "skills" / name, target / ".claude" / "skills" / name, dry_run, True, log)
    skills_dst = target / ".claude" / "skills"
    if skills_dst.exists():
        for child in sorted(skills_dst.iterdir()):
            if child.name in core_names:
                continue
            if dry_run:
                log(f"  [DRY] REMOVE derived extra {child}")
            elif child.is_dir():
                shutil.rmtree(child)
                log(f"  REMOVE derived extra {child}")
            else:
                child.unlink()
                log(f"  REMOVE derived extra {child}")
    return count


def sync_workflow_scripts(target: Path, dry_run: bool, force: bool, log: LogFn) -> int:
    src = AEGIS_ROOT / "workflows"
    dst = target / ".claude" / "workflows"
    if not dry_run:
        dst.mkdir(parents=True, exist_ok=True)
    count = 0
    allowed: set[Path] = set()
    for js in sorted(src.glob("*.js")):
        allowed.add(Path(js.name))
        if copy_file(js, dst / js.name, dry_run, True, log):
            count += 1
            if not dry_run:
                (dst / js.name).chmod(0o755)
    prune_extra_files(dst, allowed, dry_run, log)
    return count


def sync_hooks(target: Path, dry_run: bool, force: bool, log: LogFn) -> int:
    src = AEGIS_ROOT / "hooks"
    dst = target / ".claude" / "hooks"
    if not src.exists():
        log("  WARN source missing: hooks")
        return 0
    if not dry_run:
        dst.mkdir(parents=True, exist_ok=True)
    count = 0
    allowed: set[Path] = set()
    for file in sorted(src.glob("*.sh")):
        allowed.add(Path(file.name))
        if copy_file(file, dst / file.name, dry_run, True, log):
            count += 1
            if not dry_run:
                (dst / file.name).chmod(0o755)
    prune_extra_files(dst, allowed, dry_run, log)
    return count


def sync_rules(target: Path, dry_run: bool, force: bool, log: LogFn) -> int:
    dst = target / ".claude" / "rules"
    if not dry_run:
        dst.mkdir(parents=True, exist_ok=True)
    count = 0
    allowed: set[Path] = set()
    for src_dir in [AEGIS_ROOT / "rules", target / "rules"]:
        if not src_dir.exists():
            continue
        for md in sorted(src_dir.glob("*.md")):
            if md.name == "README.md":
                continue
            allowed.add(Path(md.name))
            if copy_file(md, dst / md.name, dry_run, True, log):
                count += 1
    prune_extra_files(dst, allowed, dry_run, log)
    return count


def write_project_context(target: Path, dry_run: bool, force: bool, log: LogFn) -> None:
    dst = target / "CLAUDE.md"
    if dst.exists() and not force:
        log("  SKIP CLAUDE.md (already exists)")
        return
    content = f"""# {target.name}（Claude Code 上下文）

## 项目简介

TODO: 填写本项目的业务背景和技术栈

## 开发入口

```
/do-today
/do-task <RW-xxxxx>
```

## 核心约束

- 需求 P0 缺失必须先澄清，不得猜测开发。
- 开发前必须等待用户确认计划。
- 提交前必须先执行 update-task-info skill 回填任务单。
"""
    if not dry_run:
        dst.write_text(content, encoding="utf-8", newline="\n")
    log(f"  {'[DRY]' if dry_run else 'WRITE'} CLAUDE.md")


def init_aegis_dirs(target: Path, dry_run: bool, log: LogFn) -> None:
    if dry_run:
        log("  [DRY] init .aegis/runs and .aegis/memory")
        return
    runs = target / ".aegis" / "runs"
    memory = target / ".aegis" / "memory"
    runs.mkdir(parents=True, exist_ok=True)
    memory.mkdir(parents=True, exist_ok=True)
    (runs / ".gitkeep").touch()
    lessons = memory / "lessons.md"
    if not lessons.exists():
        lessons.write_text("# Aegis 经验教训库\n\n## 待沉淀\n", encoding="utf-8", newline="\n")
    index = memory / "patterns-index.md"
    if not index.exists():
        index.write_text(
            "# Pattern 索引\n\n| 文件 | 任务类型 | 触发关键词 | 步骤数 |\n| --- | --- | --- | --- |\n",
            encoding="utf-8",
            newline="\n",
        )
    log("  INIT .aegis/runs and .aegis/memory")


def deploy_to_project(target: Path, dry_run: bool = False, force: bool = False, log: LogFn = log_print) -> int:
    target = target.expanduser().resolve()
    if not target.exists():
        raise FileNotFoundError(f"target directory does not exist: {target}")
    if not target.is_dir():
        raise NotADirectoryError(f"target is not a directory: {target}")

    log(f"\n{'[DRY RUN] ' if dry_run else ''}Deploying Aegis -> {target}\n")
    total = 0

    log("── Generate Claude runtime assets ───────────")
    total += sync_commands(target, dry_run, force, log)
    total += copy_markdown_dir(AEGIS_ROOT / "agents", target / ".claude" / "agents", dry_run, True, log)
    total += sync_core_skills(target, dry_run, force, log)
    total += sync_workflow_scripts(target, dry_run, force, log)
    total += sync_hooks(target, dry_run, force, log)
    total += sync_rules(target, dry_run, force, log)
    total += copy_markdown_dir(AEGIS_ROOT / "output-styles", target / ".claude" / "output-styles", dry_run, True, log)

    log("\n── Copy runtime files ───────────────────────")
    for src, dst in [
        (AEGIS_ROOT / ".aegis" / "templates" / "claude.md", target / ".claude" / "claude.md"),
        (AEGIS_ROOT / ".aegis" / "templates" / "statusline", target / ".claude" / "statusline"),
        (AEGIS_ROOT / "settings.json", target / ".claude" / "settings.json"),
        (AEGIS_ROOT / "settings.local.json", target / ".claude" / "settings.local.json"),
        (AEGIS_ROOT / "CLAUDE.local.md", target / ".claude" / "claude.local.md"),
        (AEGIS_ROOT / ".mcp.json", target / ".mcp.json"),
    ]:
        copy_file(src, dst, dry_run, True, log)

    if not dry_run:
        for sh in (target / ".claude" / "hooks").glob("*.sh"):
            sh.chmod(sh.stat().st_mode | 0o755)
        statusline = target / ".claude" / "statusline"
        if statusline.exists():
            statusline.chmod(statusline.stat().st_mode | 0o755)

    log("\n── Project initialization ───────────────────")
    write_project_context(target, dry_run, force, log)
    init_aegis_dirs(target, dry_run, log)
    log(f"\n{'[DRY RUN COMPLETE]' if dry_run else 'DONE'}")
    return total


def main() -> None:
    parser = argparse.ArgumentParser(description="Deploy Aegis framework to a target project")
    parser.add_argument("target", help="Target project root directory")
    parser.add_argument("--dry-run", action="store_true", help="Preview without writing")
    parser.add_argument("--force", action="store_true", help="Overwrite existing files")
    args = parser.parse_args()

    try:
        deploy_to_project(Path(args.target), dry_run=args.dry_run, force=args.force)
    except (FileNotFoundError, NotADirectoryError) as exc:
        print(f"ERROR: {exc}")
        sys.exit(1)


if __name__ == "__main__":
    main()
