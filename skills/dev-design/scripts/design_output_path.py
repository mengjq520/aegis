#!/usr/bin/env python3
"""Resolve the fixed design output path. Does not call the platform or touch business code.

Directory: design/{task_no}-{需求名称}-{设计类型}/
Documents: {需求名称}-{设计类型}.md / .docx
Diagrams: diagrams/
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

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
DIAGRAM_EXTENSIONS = {".drawio", ".png", ".svg", ".jpg", ".jpeg", ".webp", ".mmd", ".puml"}
DIAGRAM_REF = re.compile(r'(!?)\[[^\]]*\]\(\s*(?:<([^>]+)>|([^\s)]+))(?:\s+"[^"]*")?\s*\)')


def requirement_short_name(title: str) -> str:
    text = title.replace("\r\n", "\n").replace("\r", "\n").replace("\n", "")
    text = TYPE_PREFIX.sub("", text)
    text = TYPE_SUFFIX.sub("", text)
    text = ILLEGAL.sub("", text)
    text = re.sub(r"\s+", " ", text).strip(" .")
    if not text:
        raise ValueError("需求名称无法从真实需求标题得到")
    return text


def normalize_design_type(value: str) -> str:
    name = DESIGN_TYPES.get(value.strip())
    if name is None:
        raise ValueError("设计类型不明确，只接受架构设计、概要设计、详细设计")
    return name


def main_doc_filename(requirement_name: str, design_type: str) -> str:
    return f"{requirement_name}-{design_type}.md"


def output_paths(project_dir: Path, task_no: str, design_type: str, requirement_title: str) -> dict:
    if not task_no or task_no != task_no.strip() or task_no in {".", ".."} or ILLEGAL.search(task_no):
        raise ValueError("任务编号无效")
    design_type = normalize_design_type(design_type)
    short_name = requirement_short_name(requirement_title)
    directory_name = f"{task_no}-{short_name}-{design_type}"
    directory = project_dir / "design" / directory_name
    expected_name = main_doc_filename(short_name, design_type)
    expected = directory / expected_name
    word = expected.with_suffix(".docx")
    diagrams = directory / "diagrams"

    # Inspect both current and former roots before creating another directory for a task.
    task_dirs = []
    for root in (project_dir / "design", project_dir / "docs" / "design"):
        if root.is_dir():
            task_dirs.extend(path for path in root.iterdir() if path.is_dir() and path.name.startswith(f"{task_no}-"))
    candidates = sorted(path.name for path in directory.iterdir() if path.is_file() and path.suffix.lower() in {".md", ".docx"}) if directory.is_dir() else []
    misplaced = sorted(path.name for path in directory.iterdir() if path.is_file() and path.suffix.lower() in DIAGRAM_EXTENSIONS) if directory.is_dir() else []
    unexpected_docs = [name for name in candidates if name not in {expected_name, word.name}]
    other_dirs = [path for path in task_dirs if path != directory]
    error = None
    if other_dirs:
        error = "同一任务已有其他设计目录；先核对并统一原目录，不创建副本"
    elif directory.exists() and not directory.is_dir():
        error = "目标设计目录被同名文件占用"
    elif directory.is_symlink() or diagrams.is_symlink():
        error = "设计目录或 diagrams 为符号链接；先确认实际存放位置"
    elif diagrams.exists() and not diagrams.is_dir():
        error = "diagrams 路径被同名文件占用"
    elif unexpected_docs:
        error = "已有设计文档名称与任务目录不一致"
    elif misplaced:
        error = "图表文件应统一存放于 diagrams/"
    if error:
        return {
            "ok": False,
            "conflict": True,
            "error": error,
            "directory": directory.as_posix(),
            "main_doc": None,
            "word_doc": None,
            "diagrams_dir": diagrams.as_posix(),
            "candidates": sorted(path.as_posix() for path in task_dirs),
            "conflicting_files": [str(directory / name) for name in unexpected_docs + misplaced],
            "action": "verify",
        }
    return {
        "ok": True,
        "conflict": False,
        "directory": directory.as_posix(),
        "main_doc": expected.as_posix(),
        "word_doc": word.as_posix(),
        "diagrams_dir": diagrams.as_posix(),
        "candidates": candidates,
        "action": "update" if directory.is_dir() else "create",
        "requirement_name": short_name,
        "design_type": design_type,
    }


def diagram_refs(markdown: str) -> list[str]:
    refs: list[str] = []
    for match in DIAGRAM_REF.finditer(markdown):
        ref = match.group(2) or match.group(3)
        parsed = urlsplit(ref)
        if parsed.scheme or parsed.netloc or ref.startswith("#"):
            continue
        ref = unquote(parsed.path)
        if (match.group(1) or Path(ref).suffix.lower() in DIAGRAM_EXTENSIONS) and ref not in refs:
            refs.append(ref)
    return refs


def check_diagram_refs(main_doc: Path) -> dict:
    if not main_doc.is_file():
        return {"ok": False, "refs": [], "missing": [], "error": "主文档不存在"}
    text = main_doc.read_text(encoding="utf-8")
    refs = diagram_refs(text)
    root = (main_doc.parent / "diagrams").resolve()
    outside = [ref for ref in refs if not (main_doc.parent / ref).resolve().is_relative_to(root)]
    missing = [ref for ref in refs if not (main_doc.parent / ref).is_file()]
    misplaced = sorted(path.name for path in main_doc.parent.iterdir() if path.is_file() and path.suffix.lower() in DIAGRAM_EXTENSIONS)
    return {"ok": not (missing or outside or misplaced), "refs": refs, "missing": missing, "outside_diagrams": outside, "misplaced": misplaced}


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
    if args.check_refs and result.get("main_doc"):
        result["diagram_check"] = check_diagram_refs(Path(result["main_doc"]))
        result["ok"] = result["ok"] and result["diagram_check"]["ok"]
    if args.apply and result["ok"]:
        Path(result["diagrams_dir"]).mkdir(parents=True, exist_ok=True)
    sys.stdout.write(json.dumps(result, ensure_ascii=False) + "\n")
    return 0 if result["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
