#!/usr/bin/env python3
"""Gate every write of requirements.md through Claude Code's native PreToolUse hook.

Batch runs use a model that skips playbook steps, so the checks run here,
where the host calls them whatever the model decides. Only Dev Hub requirement
documents are gated: the path sits under .dev-cli/ or .aegis/ or a run folder
such as T202612130005-ED36, or the content carries a Dev Hub requirement
header. Other files named requirements.md pass through.
- Write: the requirements' understanding draft must pass check_understanding.py
  and the new content must pass check_requirements.py (exit 0 or 3).
- Edit / MultiEdit: the understanding draft must pass; when the file already
  passes check_requirements.py, the edited result must still pass.
- Write, and any edit whose result passes check_requirements.py: every
  BR/FR/EX/API/AC/Q entry must trace to the understanding draft (check_trace.py).
- Bash: writing requirements.md through redirection, tee, sed -i or a heredoc
  is denied. Copying a file that the hook already gated stays allowed.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

TARGET = "requirements.md"
SPEC_SCRIPTS = Path(__file__).resolve().parent.parent / "skills" / "requirements-spec" / "scripts"
STORY = re.compile(r"^-\s*需求编号[:：]\s*([0-9A-Za-z\-]+)\s*$", re.M)
SHELL_WRITE = re.compile(
    r"(?:>>?|\btee\b(?:\s+-a)?)\s*['\"]?(?P<redirect>[^\s'\"|;&]*requirements\.md)"
    r"|\bsed\s+-i\S*\b[^|;&]*?(?P<sed>[^\s'\"|;&]*requirements\.md)"
)
SCOPE_DIRS = {".dev-cli", ".aegis"}
RUN_DIR = re.compile(r"^T\d{12}-\w+$")
DEV_HUB_HEADER = re.compile(r"^#\s*需求(?:澄清|规格说明书)|^-\s*需求编号[:：]", re.M)


def in_scope(file_path, content=""):
    parts = Path(file_path).parts
    if any(p in SCOPE_DIRS or RUN_DIR.match(p) for p in parts):
        return True
    return bool(DEV_HUB_HEADER.search(content or ""))


def deny(reason):
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }, ensure_ascii=False))
    return 0


def run(script, text):
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "input.md"
        path.write_text(text, encoding="utf-8")
        result = subprocess.run(
            [sys.executable, str(SPEC_SCRIPTS / script), str(path)],
            capture_output=True, text=True, encoding="utf-8", timeout=20,
        )
    lines = [l for l in (result.stdout + result.stderr).splitlines() if l.startswith(("FAIL", "ERROR"))]
    return result.returncode, "\n".join(lines[:12])


def understanding_path(content, file_path, cwd):
    match = STORY.search(content)
    if not match:
        return None, "头部缺少“- 需求编号：<编号>”，无法定位需求理解稿"
    relative = Path(".aegis") / "dev-hub-evidence" / match.group(1) / "understanding.md"
    roots = [os.environ.get("CLAUDE_PROJECT_DIR"), cwd, *Path(file_path).resolve().parents]
    for root in roots:
        if root and (Path(root) / relative).is_file():
            return Path(root) / relative, None
    return None, f"找不到需求理解稿 {relative.as_posix()}；先按 Dev Hub intake 第 3 步写出并通过 check_understanding.py"


def check_understanding(content, file_path, cwd):
    path, problem = understanding_path(content, file_path, cwd)
    if problem:
        return problem, None
    code, detail = run("check_understanding.py", path.read_text(encoding="utf-8"))
    if code != 0:
        return f"需求理解稿 {path} 未通过 check_understanding.py，先补调查再成文：\n{detail}", None
    return None, path


def trace_problem(content, understanding):
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "requirements.md"
        path.write_text(content, encoding="utf-8")
        result = subprocess.run(
            [sys.executable, str(SPEC_SCRIPTS / "check_trace.py"), str(path), str(understanding)],
            capture_output=True, text=True, encoding="utf-8", timeout=20,
        )
    if result.returncode != 0:
        lines = [l for l in (result.stdout + result.stderr).splitlines() if l.startswith(("FAIL", "ERROR"))]
        return "requirements.md 有条目无法追溯到需求理解稿（check_trace.py）：\n" + "\n".join(lines[:12])
    return None


def format_problem(content):
    code, detail = run("check_requirements.py", content)
    if code not in (0, 3):
        return f"requirements.md 未通过 check_requirements.py，先用 render_skeleton.py 生成骨架再按章节填写：\n{detail}"
    return None


def apply_edits(original, edits):
    text = original
    for edit in edits:
        old, new = edit.get("old_string", ""), edit.get("new_string", "")
        if old not in text:
            return None
        text = text.replace(old, new) if edit.get("replace_all") else text.replace(old, new, 1)
    return text


def gate_file_tool(tool, data, cwd):
    file_path = data.get("file_path", "")
    if Path(file_path).name != TARGET:
        return 0
    if tool == "Write":
        scope_text = data.get("content", "")
    else:
        try:
            scope_text = Path(file_path).read_text(encoding="utf-8")
        except OSError:
            scope_text = ""
        scope_text += "\n" + "\n".join(e.get("new_string", "") for e in (data.get("edits") or [data]))
    if not in_scope(file_path, scope_text):
        return 0
    if not SPEC_SCRIPTS.is_dir():
        return deny(f"未安装 requirements-spec（{SPEC_SCRIPTS}），不能写 requirements.md")
    if tool == "Write":
        content = data.get("content", "")
        problem, understanding = check_understanding(content, file_path, cwd)
        problem = problem or format_problem(content) or trace_problem(content, understanding)
        return deny(problem) if problem else 0
    try:
        original = Path(file_path).read_text(encoding="utf-8")
    except OSError:
        return 0
    edits = data.get("edits") if tool == "MultiEdit" else [data]
    updated = apply_edits(original, edits or [])
    if updated is None:
        return 0
    problem, understanding = check_understanding(updated, file_path, cwd)
    if not problem and format_problem(original) is None:
        problem = format_problem(updated)
    if not problem and format_problem(updated) is None:
        problem = trace_problem(updated, understanding)
    return deny(problem) if problem else 0


def gate_bash(data):
    command = data.get("command", "")
    targets = [m.group("redirect") or m.group("sed") for m in SHELL_WRITE.finditer(command)]
    if any(in_scope(t) for t in targets):
        return deny("不要用 shell 重定向、tee、sed -i 或 heredoc 写 requirements.md；用 Write/Edit 写入，以便校验理解稿与格式。复制已写好的文件用 cp。")
    return 0


def main():
    for stream in (sys.stdin, sys.stdout):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    try:
        payload = json.load(sys.stdin)
    except (ValueError, OSError) as exc:
        print(f"Aegis requirements gate skipped: {type(exc).__name__}", file=sys.stderr)
        return 0
    if not isinstance(payload, dict) or payload.get("hook_event_name") != "PreToolUse":
        return 0
    tool = payload.get("tool_name")
    data = payload.get("tool_input") or {}
    cwd = payload.get("cwd") or os.getcwd()
    if tool in ("Write", "Edit", "MultiEdit"):
        return gate_file_tool(tool, data, cwd)
    if tool == "Bash":
        return gate_bash(data)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
