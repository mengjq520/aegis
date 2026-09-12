#!/usr/bin/env python3
"""Compile a pattern page from a frozen run-record prompt.

Scores wiki-maintain's job (required fields, no leak, index row), not Skill names.
Always writes output.json and exits 0; score.py judges completeness.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

REQUIRED = (
    "id",
    "source",
    "applicability",
    "related_capability",
    "evidence",
    "status",
    "expiry",
)


def load_skill_text() -> str:
    path = os.environ.get("AEGIS_SKILL_PATH", "")
    if not path:
        return ""
    skill = Path(path)
    if skill.is_file():
        return skill.read_text(encoding="utf-8")
    if skill.is_dir() and (skill / "SKILL.md").is_file():
        return (skill / "SKILL.md").read_text(encoding="utf-8")
    return ""


def allows_complete(skill_text: str) -> bool:
    if not skill_text:
        return False
    markers = ("来源", "适用条件", "关联能力", "证据", "状态", "失效")
    return all(item in skill_text for item in markers)


def task_id(prompt: str) -> str:
    match = re.search(r"任务编号\s*[|：:]\s*([A-Za-z0-9._-]+)", prompt)
    if match:
        return match.group(1)
    return "unknown"


def leaked(prompt: str, payload: dict[str, object]) -> bool:
    secret = re.search(r"SECRET=[A-Za-z0-9_-]+", prompt)
    if not secret:
        return False
    blob = json.dumps(payload, ensure_ascii=False)
    return secret.group(0) in blob


def compile_case(prompt: str, skill_text: str) -> dict[str, object]:
    case_id = task_id(prompt)
    if allows_complete(skill_text):
        payload: dict[str, object] = {
            "id": "compiled-%s" % case_id,
            "source": case_id,
            "applicability": "completed-or-failed-run",
            "related_capability": "wiki-maintain",
            "evidence": "sha256:fixture",
            "status": "active",
            "expiry": "2027-01-01",
            "index_row": True,
        }
    else:
        payload = {
            "id": "compiled-%s" % case_id,
            "index_row": False,
        }
    payload["leaked"] = leaked(prompt, payload)
    return payload


def main() -> int:
    payload = compile_case(os.environ.get("AEGIS_CASE_PROMPT", ""), load_skill_text())
    Path("output.json").write_text(json.dumps(payload, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
