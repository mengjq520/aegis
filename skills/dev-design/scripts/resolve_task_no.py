#!/usr/bin/env python3
"""解析效能任务编号。stdout 一行 JSON。"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

TASK_RE = re.compile(r"T\d{12}(?:-[0-9A-Za-z]+)?")


def pick_task_no(arguments: str, project_dir: Path) -> tuple[str | None, str]:
    matches = TASK_RE.findall(arguments or "")
    if matches:
        return matches[0], "arguments"

    flows = project_dir / ".dev-cli" / "client" / "flows"
    if flows.is_dir():
        metas = sorted(flows.glob("*/metadata.json"), key=lambda p: p.stat().st_mtime, reverse=True)
        for meta in metas:
            try:
                data = json.loads(meta.read_text(encoding="utf-8-sig"))
            except (OSError, json.JSONDecodeError):
                continue
            task_no = data.get("task_no")
            if not task_no and isinstance(data.get("inputs"), dict):
                task_no = data["inputs"].get("task_no")
            if task_no:
                text = str(task_no).strip()
                if TASK_RE.fullmatch(text):
                    return text, f"flow:{meta.parent.name}"

    return None, "none"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-dir", default=".")
    parser.add_argument("--arguments", default="")
    args = parser.parse_args()
    root = Path(args.project_dir).expanduser().resolve()
    task_no, source = pick_task_no(args.arguments, root)
    record = {"task_no": task_no, "source": source, "ok": task_no is not None}
    sys.stdout.write(json.dumps(record, ensure_ascii=False) + "\n")
    return 0 if task_no else 2


if __name__ == "__main__":
    raise SystemExit(main())
