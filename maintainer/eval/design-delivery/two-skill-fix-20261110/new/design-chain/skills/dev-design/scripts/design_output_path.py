#!/usr/bin/env python3
"""Resolve the fixed design output path. Does not call the platform or touch business code.

Directory: docs/design/{task_no}-{设计类型}/
Main document: {task_no}-{需求简称}-{设计类型}.md
Diagrams: diagrams/
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

DESIGN_TYPES = {
    "架构设计": "架构设计",
    "概要设计": "概要设计",
    "详细设计": "详细设计",
    "ARCHITECTURE": "架构设计",
    "OVERVIEW": "概要设计",
    "DETAILED": "详细设计",
}
ILLEGAL = re.compile(r'[\\/:*?"<>|\x00-\x1f]')
TYPE_PREFIX = re.compile(r"^[\[【［](架构设计|概要设计|详细设计)[\]】］]\s*")
TYPE_SUFFIX = re.compile(r"\s*[\[【［](架构设计|概要设计|详细设计)[\]】］]\s*$")
DIAGRAM_REF = re.compile(r"\[[^\]]*\]\((diagrams/[^)\s]+)\)|!\[[^\]]*\]\((diagrams/[^)\s]+)\)")


def requirement_short_name(title: str) -> str:
    text = title.replace("\r\n", "\n").replace("\r", "\n").replace("\n", "")
    text = TYPE_PREFIX.sub("", text)
    text = TYPE_SUFFIX.sub("", text)
    text = ILLEGAL.sub("", text)
    text = re.sub(r"\s+", " ", text).strip(" .")
    if not text:
        raise ValueError("需求简称无法从真实需求标题得到")
    return text


def normalize_design_type(value: str) -> str:
    name = DESIGN_TYPES.get(value.strip())
    if name is None:
        raise ValueError("设计类型不明确，只接受架构设计、概要设计、详细设计")
    return name


def main_doc_filename(task_no: str, short_name: str, design_type: str) -> str:
    return f"{task_no}-{short_name}-{design_type}.md"


def output_paths(project_dir: Path, task_no: str, design_type: str, requirement_title: str) -> dict:
    if not task_no or ILLEGAL.search(task_no) or "/" in task_no or "\\" in task_no:
        raise ValueError("任务编号无效")
    design_type = normalize_design_type(design_type)
    short_name = requirement_short_name(requirement_title)
    directory_name = f"{task_no}-{design_type}"
    directory = project_dir / "docs" / "design" / directory_name
    expected_name = main_doc_filename(task_no, short_name, design_type)
    expected = directory / expected_name
    diagrams = directory / "diagrams"
    candidates = sorted(path.name for path in directory.glob("*.md")) if directory.is_dir() else []
    if len(candidates) > 1 or (len(candidates) == 1 and candidates[0] != expected_name):
        return {
            "ok": False,
            "conflict": True,
            "directory": directory.as_posix(),
            "main_doc": None,
            "diagrams_dir": diagrams.as_posix(),
            "candidates": [f"{directory.as_posix()}/{name}" for name in candidates],
            "action": "verify",
        }
    return {
        "ok": True,
        "conflict": False,
        "directory": directory.as_posix(),
        "main_doc": expected.as_posix(),
        "diagrams_dir": diagrams.as_posix(),
        "candidates": candidates,
        "action": "update" if candidates else "create",
        "requirement_short_name": short_name,
        "design_type": design_type,
    }


def diagram_refs(markdown: str) -> list[str]:
    refs: list[str] = []
    for match in DIAGRAM_REF.finditer(markdown):
        ref = match.group(1) or match.group(2)
        if ref not in refs:
            refs.append(ref)
    return refs


def check_diagram_refs(main_doc: Path) -> dict:
    if not main_doc.is_file():
        return {"ok": False, "refs": [], "missing": [], "error": "主文档不存在"}
    text = main_doc.read_text(encoding="utf-8")
    refs = diagram_refs(text)
    missing = [ref for ref in refs if not (main_doc.parent / ref).is_file()]
    return {"ok": not missing, "refs": refs, "missing": missing}


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Resolve the fixed design document path")
    parser.add_argument("--project-dir", default=".")
    parser.add_argument("--task-no", required=True)
    parser.add_argument("--design-type", required=True)
    parser.add_argument("--requirement-title", required=True)
    parser.add_argument("--apply", action="store_true", help="Create the directory and diagrams folder only")
    parser.add_argument("--check-refs", action="store_true")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    project_dir = Path(args.project_dir).expanduser().resolve()
    try:
        result = output_paths(project_dir, args.task_no, args.design_type, args.requirement_title)
    except ValueError as exc:
        sys.stdout.write(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False) + "\n")
        return 2
    if args.apply and result["ok"]:
        Path(result["diagrams_dir"]).mkdir(parents=True, exist_ok=True)
    if args.check_refs and result.get("main_doc"):
        result["diagram_check"] = check_diagram_refs(Path(result["main_doc"]))
        result["ok"] = result["ok"] and result["diagram_check"]["ok"]
    sys.stdout.write(json.dumps(result, ensure_ascii=False) + "\n")
    return 0 if result["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
