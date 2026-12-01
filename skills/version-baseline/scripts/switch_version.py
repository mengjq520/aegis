#!/usr/bin/env python3
"""统一切换工作区内所有子 git 仓库到指定版本分支。

用法示例：
    python3 scripts/switch_version.py --version XBRL6.5V202503.03.009 --mode develop
    python3 scripts/switch_version.py --version XBRL6.5V202503.03.009 --mode release --dirty skip
    python3 scripts/switch_version.py --version XBRL6.5V202503.03.009 --dry-run

约束：
- 只扫描 --root 的直接子目录（含 .git 即视为仓库），不递归进入嵌套仓库。
- 不执行 reset --hard、clean、force push、merge、rebase。
- 脏工作区默认 stash（可回滚），可选 skip / abort。
- `.claude` 是符号链接时，切换期间临时移开，结束后恢复。
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from dataclasses import dataclass, field


def git(repo: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", repo, *args],
        capture_output=True,
        text=True,
    )


def git_ok(repo: str, *args: str) -> str | None:
    proc = git(repo, *args)
    return proc.stdout.strip() if proc.returncode == 0 else None


def discover(root: str, only: list[str] | None) -> list[str]:
    repos: list[str] = []
    for name in sorted(os.listdir(root)):
        if name.startswith("."):
            continue
        path = os.path.join(root, name)
        if not os.path.isdir(path):
            continue
        if only and name not in only:
            continue
        if os.path.isdir(os.path.join(path, ".git")) or os.path.isfile(
            os.path.join(path, ".git")
        ):
            repos.append(path)
    return repos


def resolve_target(
    repo: str, version: str, mode: str, do_fetch: bool
) -> tuple[str | None, str | None, str | None]:
    if mode == "develop":
        candidates = [f"{version}-develop", version]
    elif mode == "release":
        candidates = [f"{version}-release", version]
    elif mode == "exact":
        candidates = [version]
    else:
        candidates = [
            version,
            f"{version}-develop",
            f"{version}-release",
            f"{version}-dev",
        ]

    for name in candidates:
        if do_fetch:
            git(repo, "fetch", "origin", name)
        sha = git_ok(repo, "rev-parse", "--verify", "-q", f"refs/remotes/origin/{name}")
        if sha:
            return name, sha, None
    return None, None, f"remotes/origin 下未找到候选分支: {', '.join(candidates)}"


def move_symlink_aside(repo: str) -> str | None:
    """.claude 是符号链接时临时移开，返回备份路径。"""
    path = os.path.join(repo, ".claude")
    if os.path.islink(path):
        backup = path + f".symlink.bak.{os.getpid()}"
        os.rename(path, backup)
        return backup
    return None


def restore_symlink(repo: str, backup: str | None) -> str | None:
    if not backup:
        return None
    if not os.path.exists(backup):
        return None
    path = os.path.join(repo, ".claude")
    if not os.path.exists(path):
        os.rename(backup, path)
        return "restored"
    if os.path.isdir(path) and not os.listdir(path):
        os.rmdir(path)
        os.rename(backup, path)
        return "restored"
    return f"left-as {os.path.basename(backup)}（.claude 已被目标分支占用）"


def dirty_entries(repo: str) -> list[str]:
    out = git_ok(repo, "status", "--porcelain")
    if out is None:
        return ["<git status failed>"]
    return [line for line in out.splitlines() if line.strip()]


@dataclass
class Result:
    repo: str
    status: str
    branch: str = "-"
    head: str = "-"
    detail: str = ""


def switch_repo(
    repo: str,
    version: str,
    mode: str,
    dirty_policy: str,
    do_fetch: bool,
    dry_run: bool,
    stash_msg: str,
) -> Result:
    name = os.path.basename(repo)
    branch, target_sha, err = resolve_target(repo, version, mode, do_fetch)
    if not branch:
        return Result(name, "BRANCH_NOT_FOUND", detail=err or "")

    backup = None
    try:
        backup = move_symlink_aside(repo)

        current = git_ok(repo, "rev-parse", "--abbrev-ref", "HEAD") or "-"
        current_sha = git_ok(repo, "rev-parse", "--short", "HEAD") or "-"
        entries = dirty_entries(repo)

        head_sha = git_ok(repo, "rev-parse", "HEAD") or ""
        if current == branch and head_sha == target_sha:
            return Result(name, "ALREADY", branch, current_sha)

        if entries:
            print(f"  [{name}] 工作区有 {len(entries)} 项变更")
            for line in entries[:10]:
                print(f"      {line}")
            if dirty_policy == "abort":
                return Result(name, "DIRTY_ABORTED", current, current_sha)
            if dirty_policy == "skip":
                return Result(name, "SKIPPED_DIRTY", current, current_sha)
            if dry_run:
                print(f"  [{name}] [dry-run] 将 stash 后切换到 {branch}")
            else:
                stash = git(repo, "stash", "push", "-u", "-m", stash_msg)
                if stash.returncode != 0:
                    return Result(
                        name,
                        "STASH_FAILED",
                        current,
                        current_sha,
                        stash.stderr.strip(),
                    )
                print(f"  [{name}] 已 stash: {stash_msg}")

        if dry_run:
            print(f"  [{name}] [dry-run] {current} -> {branch} ({target_sha[:9]})")
            return Result(name, "WOULD_SWITCH", branch, current_sha)

        if git_ok(repo, "rev-parse", "--verify", "-q", f"refs/heads/{branch}"):
            proc = git(repo, "switch", branch)
            upstream = git_ok(
                repo, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}"
            )
            if upstream is None:
                git(repo, "branch", "--set-upstream-to", f"origin/{branch}", branch)
        else:
            proc = git(repo, "switch", "--no-guess", "-c", branch, "--track", f"origin/{branch}")

        if proc.returncode != 0:
            return Result(
                name, "SWITCH_FAILED", current, current_sha, proc.stderr.strip()
            )

        new_branch = git_ok(repo, "rev-parse", "--abbrev-ref", "HEAD") or "-"
        new_sha = git_ok(repo, "rev-parse", "--short", "HEAD") or "-"
        if (git_ok(repo, "rev-parse", "HEAD") or "") != target_sha:
            return Result(
                name,
                "HEAD_MISMATCH",
                new_branch,
                new_sha,
                f"期望 {target_sha[:9]}",
            )
        return Result(name, "SWITCHED", new_branch, new_sha)
    finally:
        note = restore_symlink(repo, backup)
        if note and note != "restored":
            print(f"  [{name}] .claude {note}")


def main() -> int:
    parser = argparse.ArgumentParser(description="统一切换工作区所有子 git 仓库版本")
    parser.add_argument("--root", default=os.getcwd(), help="工作区根目录，默认当前目录")
    parser.add_argument("--version", required=True, help="版本号，如 XBRL6.5V202503.03.009")
    parser.add_argument(
        "--mode",
        choices=["auto", "develop", "release", "exact"],
        default="auto",
        help="分支后缀策略，默认 auto（依次尝试 精确/-develop/-release/-dev）",
    )
    parser.add_argument(
        "--dirty",
        choices=["stash", "skip", "abort"],
        default="stash",
        help="脏工作区处理策略，默认 stash",
    )
    parser.add_argument("--repos", default="", help="只处理指定仓库名，逗号分隔")
    parser.add_argument("--no-fetch", action="store_true", help="跳过 git fetch")
    parser.add_argument("--dry-run", action="store_true", help="只预检不切换")
    parser.add_argument(
        "--stash-message",
        default="",
        help="自定义 stash 说明，默认自动生成",
    )
    args = parser.parse_args()

    root = os.path.abspath(args.root)
    only = [x.strip() for x in args.repos.split(",") if x.strip()] or None
    repos = discover(root, only)
    if not repos:
        print("未发现任何子 git 仓库", file=sys.stderr)
        return 2

    stash_msg = args.stash_message or f"pre-switch {args.version} {args.mode}"
    print(f"根目录: {root}")
    print(f"目标版本: {args.version} (mode={args.mode}, dirty={args.dirty})")
    print(f"仓库: {', '.join(os.path.basename(r) for r in repos)}")
    print()

    results: list[Result] = []
    for repo in repos:
        print(f"==> {os.path.basename(repo)}")
        results.append(
            switch_repo(
                repo,
                args.version,
                args.mode,
                args.dirty,
                not args.no_fetch,
                args.dry_run,
                stash_msg,
            )
        )
        print()

    print("结果汇总")
    print(f"{'仓库':<24}{'状态':<18}{'分支':<40}{'HEAD'}")
    for r in results:
        print(f"{r.repo:<24}{r.status:<18}{r.branch:<40}{r.head}")
        if r.detail:
            print(f"    说明: {r.detail}")

    failed = {"BRANCH_NOT_FOUND", "DIRTY_ABORTED", "STASH_FAILED", "SWITCH_FAILED", "HEAD_MISMATCH"}
    return 1 if any(r.status in failed for r in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
