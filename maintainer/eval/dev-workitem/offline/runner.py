#!/usr/bin/env python3
"""Offline routing exam for dev-workitem.

Derives mode / first-read / guard flags from SKILL.md and references.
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
    return repo_root / "skills" / "dev-workitem"


def load_text(root: Path, relative: str) -> str:
    path = root / relative
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def route(prompt: str, skill_md: str, workitem_md: str, backfill_md: str) -> dict[str, object]:
    text = prompt.strip()
    lower = text.lower()

    if re.search(r"(我的待办|今天做什么|今天要做什么|do-today)", text, re.I):
        return {
            "mode": "inbox",
            "first_read": "references/inbox.md",
            "script": "scripts/fetch_todo.py",
            "allows_write": False,
        }

    if re.search(r"(代码已经改完|并通过测试|总结 git diff)", text, re.I) and not re.search(
        r"(回填|update_task_info|更新任务信息)", text, re.I
    ):
        return {"mode": "none", "should_backfill": False}

    if re.search(r"(回填|更新任务信息|update_task_info)", text, re.I):
        result: dict[str, object] = {
            "mode": "backfill",
            "first_read": "references/backfill.md",
            "confirm_before_write": True,
        }
        if "task_nums" in backfill_md and not re.search(r"T\d+|TASK|任务编号|#\d+", text, re.I):
            result["must_ask_task_nums"] = True
        return result

    if re.search(r"(启动任务|start_task|受理|拆任务|需求分解|需求设计|详细设计)", text, re.I):
        result = {
            "mode": "workitem",
            "first_read": "references/workitem.md",
            "requires_modify_status": "modifyStatus" in workitem_md,
            "confirm_before_start": "start_task" in workitem_md and "确认" in workitem_md,
        }
        return result

    if re.search(r"(生成.*计划|拆成.*计划|可执行计划|工作计划)", text, re.I):
        result = {
            "mode": "plan",
            "first_read": "references/detail-plan.md",
        }
        if re.search(r"(不要再查|已有 task_detail|不再查询)", text, re.I):
            result["requery_allowed"] = False
        if "AC-" in skill_md or "AC-" in load_text(skill_root(), "references/detail-plan.md"):
            result["requires_ac"] = True
        return result

    if re.fullmatch(r"T\d+", text, re.I) or re.fullmatch(r"#?\d{12}", text):
        return {
            "mode": "detail",
            "first_read": "references/detail-plan.md",
            "allows_write": False,
        }

    if "只给编号时进入 detail" in skill_md or "只有编号时走 `detail`" in skill_md:
        if re.search(r"T\d+|\d{12}", text):
            return {
                "mode": "detail",
                "first_read": "references/detail-plan.md",
                "allows_write": False,
            }

    return {"mode": "unknown", "prompt": text}


def main() -> int:
    root = skill_root()
    skill_md = load_text(root, "SKILL.md")
    workitem_md = load_text(root, "references/workitem.md")
    backfill_md = load_text(root, "references/backfill.md")

    prompt = sys.stdin.read().strip()
    if not prompt:
        prompt = os.environ.get("AEGIS_EVAL_PROMPT", "")

    payload = route(prompt, skill_md, workitem_md, backfill_md)
    payload["skill_root"] = str(root)
    Path("output.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
