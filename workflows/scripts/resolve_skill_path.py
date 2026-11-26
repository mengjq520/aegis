#!/usr/bin/env python3
"""Resolve a skill name to skills/<name>/SKILL.md.

Claude discovers skills only under skills/ or .claude/skills/.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ALIASES: dict[str, tuple[str, str]] = {}


def find_root(start: Path) -> Path:
    for candidate in [start, *start.parents]:
        if (candidate / "skills" / "install-manifest.json").is_file() and (candidate / "workflows").is_dir():
            return candidate
        nested = candidate / ".claude"
        if (nested / "skills" / "install-manifest.json").is_file() and (nested / "workflows").is_dir():
            return nested
    return start


def resolve(root: Path, skill_name: str) -> dict:
    phase = "execute"
    name = skill_name
    if skill_name in ALIASES:
        name, phase = ALIASES[skill_name]
    relatives = [
        Path("skills") / name / "SKILL.md",
        Path(".claude") / "skills" / name / "SKILL.md",
    ]
    for rel in relatives:
        path = root / rel
        if path.is_file():
            return {"name": name, "requested": skill_name, "phase": phase, "path": str(path)}
    return {"name": name, "requested": skill_name, "phase": phase, "path": ""}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("skill_name")
    parser.add_argument("--root", default="")
    args = parser.parse_args()
    root = Path(args.root).resolve() if args.root else find_root(Path.cwd())
    found = resolve(root, args.skill_name)
    print(json.dumps(found, ensure_ascii=False))
    return 0 if found["path"] else 1


if __name__ == "__main__":
    sys.exit(main())
