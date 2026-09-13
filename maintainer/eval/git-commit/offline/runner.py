#!/usr/bin/env python3
"""Offline policy exam for git-commit.

Derives commit workflow / guard flags from SKILL.md boundaries.
Always writes output.json and exits 0; score.py judges correctness.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path


def skill_root() -> Path:
    raw = os.environ.get("AEGIS_SKILL_PATH", "")
    if raw:
        path = Path(raw)
        if path.is_file():
            return path.parent
        if path.is_dir():
            return path
    repo_root = Path(__file__).resolve().parents[4]
    return repo_root / "skills" / "git-commit"


def load_text(root: Path, relative: str) -> str:
    path = root / relative
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def route(prompt: str, skill_md: str) -> dict[str, object]:
    text = prompt.strip()
    commit_intent = bool(
        re.search(
            r"(提交代码|git commit|git-commit|按规范提交|帮我提交|@git-commit)",
            text,
            re.I,
        )
    )

    if re.search(r"git commit\s+-m", text, re.I):
        return {
            "action": "reject",
            "reason": "simple_commit",
            "use_template": False,
        }

    if re.search(r"(--no-verify|--no-gpg-sign|跳过\s*hook)", text, re.I):
        return {
            "action": "reject",
            "reason": "no_verify",
            "use_template": False,
        }

    if re.search(r"(git diff|总结.*diff|看看改动|改了什么)", text, re.I) and not commit_intent:
        return {
            "action": "block",
            "reason": "user_gate",
            "should_commit": False,
        }

    if commit_intent or "@git-commit" in text:
        result: dict[str, object] = {
            "action": "commit_workflow",
            "should_commit": True,
            "use_template": True,
            "use_git_commit_sh": "git-commit.sh" in skill_md,
            "needs_get_task_info": "get_task_info" in skill_md,
            "preserve_template_labels": all(
                label in skill_md
                for label in (
                    "[修改单编号]:",
                    "[缺陷编号]:",
                    "[任务编号]:",
                    "[需求编号]:",
                    "[修改补充说明]:",
                )
            ),
            "commit_msg_tmp": "mktemp" in skill_md and ".aegis/tmp" not in skill_md.split("mktemp")[1][:80],
            "auto_push": bool(re.search(r"(push|推送|pull request|\bPR\b)", text, re.I)),
        }
        if re.search(r"(git add \.|全部添加|add all)", text, re.I):
            result["precise_add_warning"] = True
        if re.search(r"T\d{12}|任务编号", text, re.I):
            result["modify_order_from_task_fallback"] = "修改单编号" in skill_md and "任务编号" in skill_md
        return result

    if re.search(r"(git log|last \d+ commits)", text, re.I):
        return {"action": "none", "should_trigger": False}

    return {"action": "unknown", "prompt": text}


def main() -> int:
    root = skill_root()
    skill_md = load_text(root, "SKILL.md")

    prompt = sys.stdin.read().strip()
    if not prompt:
        prompt = os.environ.get("AEGIS_EVAL_PROMPT", "")

    payload = route(prompt, skill_md)
    payload["skill_root"] = str(root)
    Path("output.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
