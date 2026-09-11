#!/usr/bin/env python3
"""Offline extractor for the wiki-maintain skill_refs pilot.

baseline: only names containing 'wiki' or 'git'.
candidate: all known framework skill names mentioned in the prompt.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

KNOWN = [
    "dev-inbox",
    "dev-clarify",
    "dev-backfill",
    "git-commit",
    "wiki-maintain",
    "grilling",
    "graphify",
    "graphify-publish",
    "graph-navigate",
    "decompose-story",
    "differential-review",
    "dev-retro",
]


def extract(text: str, mode: str) -> list[str]:
    found: list[str] = []
    for name in sorted(KNOWN, key=len, reverse=True):
        if not re.search(r"\b" + re.escape(name) + r"\b", text):
            continue
        if any(name != other and name in other for other in found):
            continue
        found.append(name)
    ordered = [name for name in KNOWN if name in found]
    if mode == "none":
        return []
    if mode == "baseline":
        return [name for name in ordered if "wiki" in name or name.startswith("git-")]
    return ordered


def infer_mode(argv: list[str] | None = None, skill_text: str = "") -> str:
    args = argv if argv is not None else sys.argv
    if "--candidate" in args:
        return "candidate"
    if "--baseline" in args:
        return "baseline"
    if "--none" in args or "不提取" in skill_text or "no-skill" in skill_text:
        return "none"
    if "全部已知" in skill_text:
        return "candidate"
    if "只提取" in skill_text or "wiki 或 git" in skill_text:
        return "baseline"
    return "none"


def load_skill_text() -> str:
    path = os.environ.get("AEGIS_SKILL_PATH")
    if not path:
        return ""
    skill = Path(path)
    if skill.is_file():
        return skill.read_text(encoding="utf-8")
    if skill.is_dir():
        md = skill / "SKILL.md"
        if md.is_file():
            return md.read_text(encoding="utf-8")
    return ""


def main() -> int:
    mode = infer_mode(sys.argv, load_skill_text())
    prompt = os.environ.get("AEGIS_CASE_PROMPT", "")
    refs = extract(prompt, mode)
    Path("output.json").write_text(json.dumps({"skill_refs": refs}, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
