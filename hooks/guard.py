#!/usr/bin/env python3
"""Gate Dev Hub document writes, handoff receipts, and platform writes through PreToolUse.

Gated surfaces:
- requirements.md (in scope): check_understanding.py -> check_requirements.py -> check_trace.py
- technical-design.md (in scope): check_design.py
- task-handoff.json (in scope): check_handoff.py
- Bash: deny shell writes, overwrites, copies/moves, dd, and inline-script writes
  targeting in-scope gated files.
- Dev Hub write MCP tools (update_task_info, finish_task, finish_develop_task,
  submit_task_workload, upload_file, create_task): require a READY validator receipt.

Failure policy:
- Malformed JSON / non-PreToolUse payload: log to stderr, exit 0 (consistent with route.py).
- UTF-8 decode error, validator timeout, or unexpected exception inside gated scope:
  explicitly deny (exit 0 with permissionDecision="deny") so crashes never silently allow.
- Unexpected exception outside gated scope: log to stderr, exit 0.
"""
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SPEC_SCRIPTS = ROOT_DIR / "skills" / "requirements-spec" / "scripts"
DESIGN_SCRIPTS = ROOT_DIR / "skills" / "design-spec" / "scripts"
HANDOFF_SCRIPTS = ROOT_DIR / "skills" / "dev-hub-task-handoff" / "scripts"

GATED_FILES = ("requirements.md", "technical-design.md", "task-handoff.json")
GATED_PATTERN = r"(?:requirements\.md|technical-design\.md|task-handoff\.json)"

STORY = re.compile(r"^-\s*需求编号[:：]\s*([0-9A-Za-z\-]+)\s*$", re.M)
SCOPE_DIRS = {".dev-cli", ".aegis"}
RUN_DIR = re.compile(r"^T\d{12}-\w+$")
DEV_HUB_HEADER = re.compile(r"^#\s*需求(?:澄清|规格说明书)|^-\s*需求编号[:：]", re.M)
DESIGN_HEADER = re.compile(r"^#\s*(?:概要|详细|架构)设计说明书", re.M)

SHELL_WRITE = re.compile(
    rf"(?:(?:\d?>\s*\||>>?|(?<!\d)1>>?|\btee\b(?:\s+-a)?)\s*['\"]?(?P<redirect>[^\s'\"|;&]*{GATED_PATTERN}))"
    rf"|(?:\bsed\s+-i\S*\b[^|;&]*?(?P<sed>[^\s'\"|;&]*{GATED_PATTERN}))"
    rf"|(?:\bperl\b[^|;&]*?-[a-zA-Z]*i[^|;&]*?(?P<perl_i>[^\s'\"|;&]*{GATED_PATTERN}))"
    rf"|(?:\bdd\b[^|;&]*?\bof=['\"]?(?P<dd>[^\s'\"|;&]*{GATED_PATTERN}))"
    rf"|(?:\b(?:truncate|sponge)\b[^|;&]*?(?P<trunc>[^\s'\"|;&]*{GATED_PATTERN}))"
)
INLINE_INTERPRETER = re.compile(
    r"\b(?:python3?|node|perl|ruby|awk|gawk|php)\b\s+(?:-\S+\s+)*-(?:c|e|E)\b"
)
GATED_PATH_IN_CMD = re.compile(rf"[^\s'\"|;&()]*{GATED_PATTERN}")
DEV_HUB_WRITE_MCP = re.compile(
    r"^mcp__[^_]*dev[-_]?hub[^_]*__(update_task_info|finish_task|finish_develop_task|submit_task_workload|create_task|upload_file)$"
)
EVIDENCE_WRITE_TOOLS = {
    "update_task_info",
    "finish_task",
    "finish_develop_task",
    "submit_task_workload",
    "upload_file",
}


def validator_timeout():
    raw = os.environ.get("AEGIS_GUARD_TIMEOUT", "20")
    try:
        val = float(raw)
        return val if val > 0 else 20.0
    except ValueError:
        return 20.0


def path_in_scope(file_path):
    parts = Path(file_path).parts
    return any(p in SCOPE_DIRS or RUN_DIR.match(p) for p in parts)


def in_scope(file_path, content=""):
    if path_in_scope(file_path):
        return True
    name = Path(file_path).name
    if name == "requirements.md":
        return bool(DEV_HUB_HEADER.search(content or ""))
    if name == "technical-design.md":
        return bool(DESIGN_HEADER.search(content or ""))
    if name == "task-handoff.json":
        text = content or ""
        return '"source"' in text and '"target"' in text
    return False


def deny(reason):
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }, ensure_ascii=False))
    return 0


def run_script(script_path, args):
    timeout = validator_timeout()
    try:
        result = subprocess.run(
            [sys.executable, str(script_path), *args],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return 124, f"ERROR  校验脚本 {script_path.name} 执行超时（>{timeout:g}s），已按安全策略阻断"
    except OSError as exc:
        return 127, f"ERROR  无法执行校验脚本 {script_path.name}：{exc}"
    combined = result.stdout + "\n" + result.stderr
    lines = [l for l in combined.splitlines() if l.startswith(("FAIL", "ERROR"))]
    if not lines and result.returncode != 0:
        lines = [l for l in combined.splitlines() if l.strip()][:8]
    return result.returncode, "\n".join(lines[:12])


def run_temp(script_path, text, suffix=".md", extra_args=()):
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / f"input{suffix}"
        path.write_text(text, encoding="utf-8")
        return run_script(script_path, [str(path), *extra_args])


def project_roots(file_path, cwd):
    candidates = [os.environ.get("CLAUDE_PROJECT_DIR"), cwd]
    if file_path:
        try:
            candidates.extend(Path(file_path).resolve().parents)
        except OSError:
            pass
    seen, out = set(), []
    for root in candidates:
        if not root:
            continue
        p = Path(root)
        key = str(p)
        if key not in seen:
            seen.add(key)
            out.append(p)
    return out


def understanding_path(content, file_path, cwd):
    match = STORY.search(content)
    if not match:
        return None, None, "头部缺少“- 需求编号：<编号>”，无法定位需求理解稿"
    relative = Path(".aegis") / "dev-hub-evidence" / match.group(1) / "understanding.md"
    for root in project_roots(file_path, cwd):
        candidate = root / relative
        if candidate.is_file():
            return candidate, root, None
    return None, None, f"找不到需求理解稿 {relative.as_posix()}；先按 Dev Hub intake 第 3 步写出并通过 check_understanding.py"


def check_understanding(content, file_path, cwd):
    path, root, problem = understanding_path(content, file_path, cwd)
    if problem:
        return problem, None
    try:
        path.read_text(encoding="utf-8")
    except UnicodeError as exc:
        return f"需求理解稿 {path} 不是合法的 UTF-8 编码（{type(exc).__name__}），请修复后再写入 requirements.md", None
    except OSError as exc:
        return f"无法读取需求理解稿 {path}：{exc}", None
    args = [str(path)]
    if root:
        args.extend(["--root", str(root)])
    code, detail = run_script(SPEC_SCRIPTS / "check_understanding.py", args)
    if code != 0:
        return f"需求理解稿 {path} 未通过 check_understanding.py，先补调查再成文：\n{detail}", None
    return None, path


def trace_problem(content, understanding):
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "requirements.md"
        path.write_text(content, encoding="utf-8")
        code, detail = run_script(SPEC_SCRIPTS / "check_trace.py", [str(path), str(understanding)])
    if code != 0:
        return "requirements.md 有条目无法追溯到需求理解稿（check_trace.py）：\n" + detail
    return None


def format_problem(content):
    code, detail = run_temp(SPEC_SCRIPTS / "check_requirements.py", content)
    if code not in (0, 3):
        return f"requirements.md 未通过 check_requirements.py，先用 render_skeleton.py 生成骨架再按章节填写：\n{detail}"
    return None


def design_problem(content):
    code, detail = run_temp(DESIGN_SCRIPTS / "check_design.py", content)
    if code not in (0, 3):
        return f"technical-design.md 未通过 check_design.py，请按对应设计模板修正：\n{detail}"
    return None


def handoff_problem(content):
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "task-handoff.json"
        path.write_text(content, encoding="utf-8")
        timeout = validator_timeout()
        try:
            result = subprocess.run(
                [sys.executable, str(HANDOFF_SCRIPTS / "check_handoff.py"), str(path)],
                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            return f"task-handoff.json 校验超时（>{timeout:g}s），已按安全策略阻断"
        except OSError as exc:
            return f"无法执行 check_handoff.py：{exc}"
    if result.returncode != 0:
        detail = result.stdout.strip() or result.stderr.strip()
        return f"task-handoff.json 未通过 check_handoff.py：\n{detail[:600]}"
    return None


def apply_edits(original, edits):
    text = original
    for edit in edits:
        old, new = edit.get("old_string", ""), edit.get("new_string", "")
        if old not in text:
            return None
        text = text.replace(old, new) if edit.get("replace_all") else text.replace(old, new, 1)
    return text


def read_utf8_for_edit(file_path, scope_state):
    try:
        return Path(file_path).read_text(encoding="utf-8"), None
    except UnicodeError as exc:
        if scope_state["in_scope"]:
            return None, f"{file_path} 不是合法的 UTF-8 编码（{type(exc).__name__}），拒绝继续编辑"
        return None, None
    except OSError:
        return None, None


def gate_requirements(tool, data, file_path, cwd, scope_state):
    if not SPEC_SCRIPTS.is_dir():
        return deny(f"未安装 requirements-spec（{SPEC_SCRIPTS}），不能写 requirements.md")
    if tool == "Write":
        content = data.get("content", "")
        problem, understanding = check_understanding(content, file_path, cwd)
        problem = problem or format_problem(content) or trace_problem(content, understanding)
        return deny(problem) if problem else 0
    original, read_err = read_utf8_for_edit(file_path, scope_state)
    if read_err:
        return deny(read_err)
    if original is None:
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


def gate_design(tool, data, file_path, scope_state):
    if not DESIGN_SCRIPTS.is_dir():
        return deny(f"未安装 design-spec（{DESIGN_SCRIPTS}），不能写 technical-design.md")
    if tool == "Write":
        problem = design_problem(data.get("content", ""))
        return deny(problem) if problem else 0
    original, read_err = read_utf8_for_edit(file_path, scope_state)
    if read_err:
        return deny(read_err)
    if original is None:
        return 0
    edits = data.get("edits") if tool == "MultiEdit" else [data]
    updated = apply_edits(original, edits or [])
    if updated is None:
        return 0
    if design_problem(original) is None:
        problem = design_problem(updated)
        if problem:
            return deny(problem)
    return 0


def gate_handoff(tool, data, file_path, scope_state):
    if not HANDOFF_SCRIPTS.is_dir():
        return deny(f"未安装 dev-hub-task-handoff（{HANDOFF_SCRIPTS}），不能写 task-handoff.json")
    if tool == "Write":
        problem = handoff_problem(data.get("content", ""))
        return deny(problem) if problem else 0
    original, read_err = read_utf8_for_edit(file_path, scope_state)
    if read_err:
        return deny(read_err)
    if original is None:
        return 0
    edits = data.get("edits") if tool == "MultiEdit" else [data]
    updated = apply_edits(original, edits or [])
    if updated is None:
        return 0
    problem = handoff_problem(updated)
    return deny(problem) if problem else 0


def gate_file_tool(tool, data, cwd, scope_state):
    file_path = data.get("file_path", "")
    name = Path(file_path).name
    if name not in GATED_FILES:
        return 0
    if tool == "Write":
        scope_text = data.get("content", "")
    else:
        try:
            scope_text = Path(file_path).read_text(encoding="utf-8")
        except UnicodeError as exc:
            if path_in_scope(file_path):
                scope_state["in_scope"] = True
                return deny(f"{file_path} 不是合法的 UTF-8 编码（{type(exc).__name__}），拒绝继续编辑")
            scope_text = ""
        except OSError:
            scope_text = ""
        scope_text += "\n" + "\n".join(e.get("new_string", "") for e in (data.get("edits") or [data]))
    if not in_scope(file_path, scope_text):
        return 0
    scope_state["in_scope"] = True
    if name == "requirements.md":
        return gate_requirements(tool, data, file_path, cwd, scope_state)
    if name == "technical-design.md":
        return gate_design(tool, data, file_path, scope_state)
    if name == "task-handoff.json":
        return gate_handoff(tool, data, file_path, scope_state)
    return 0


def _split_shell_segments(command):
    return re.split(r"(?:&&|\|\||[|;\n])", command)


def _copy_move_targets(command):
    """Extract destination paths from cp/mv/install commands targeting gated files."""
    targets = []
    for seg in _split_shell_segments(command):
        seg = seg.strip()
        if not seg:
            continue
        try:
            tokens = shlex.split(seg)
        except ValueError:
            tokens = seg.split()
        if not tokens:
            continue
        # Strip leading env assignments (e.g. FOO=1 cp ...)
        idx = 0
        while idx < len(tokens) and "=" in tokens[idx] and not tokens[idx].startswith("-"):
            idx += 1
        if idx >= len(tokens):
            continue
        cmd = Path(tokens[idx]).name
        if cmd not in ("cp", "mv", "install"):
            continue
        args = []
        skip_next = False
        target_dir = None
        for tok in tokens[idx + 1:]:
            if skip_next:
                target_dir = tok
                skip_next = False
                continue
            if tok in ("-t", "--target-directory"):
                skip_next = True
                continue
            if tok.startswith("--target-directory="):
                target_dir = tok.split("=", 1)[1]
                continue
            if tok.startswith("-"):
                continue
            args.append(tok)
        if target_dir:
            for src in args:
                targets.append(str(Path(target_dir) / Path(src).name))
        elif len(args) >= 2:
            dest = args[-1]
            if Path(dest).name in GATED_FILES:
                targets.append(dest)
            else:
                for src in args[:-1]:
                    if Path(src).name in GATED_FILES:
                        targets.append(str(Path(dest) / Path(src).name))
    return targets


def gate_bash(data, scope_state):
    command = data.get("command", "")
    if not any(name in command for name in GATED_FILES):
        return 0
    targets = []
    for m in SHELL_WRITE.finditer(command):
        t = m.group("redirect") or m.group("sed") or m.group("perl_i") or m.group("dd") or m.group("trunc")
        if t:
            targets.append(t)
    targets.extend(_copy_move_targets(command))
    if any(path_in_scope(t) for t in targets):
        scope_state["in_scope"] = True
        return deny(
            "不要用 shell 重定向、tee、sed -i、cp/mv、dd 或覆盖命令写受控文档"
            "（requirements.md / technical-design.md / task-handoff.json）；"
            "请使用 Write/Edit 工具，以便触发门禁校验。"
        )
    if INLINE_INTERPRETER.search(command):
        paths = GATED_PATH_IN_CMD.findall(command)
        if any(path_in_scope(p) for p in paths):
            scope_state["in_scope"] = True
            return deny(
                "不要用 python/node/perl/ruby/awk 等内联脚本写入受控文档"
                "（requirements.md / technical-design.md / task-handoff.json）；"
                "请使用 Write/Edit 工具，以便触发门禁校验。"
            )
    return 0


def _extract_task_id(tool_name, data):
    if tool_name == "create_task":
        for key in ("pre_task_number", "source_task_number", "story_num"):
            val = data.get(key)
            if isinstance(val, str) and val.strip():
                return val.strip()
        return None
    for key in ("task_nums", "task_number", "task_num", "object_id", "story_num"):
        val = data.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()
        if isinstance(val, list) and val and isinstance(val[0], str) and val[0].strip():
            return val[0].strip()
    return None


def _receipt_dirs(cwd, task_id):
    dirs = []
    env_dir = os.environ.get("AEGIS_GATE_RECEIPT_DIR")
    if env_dir:
        dirs.append(Path(env_dir))
    for root in project_roots("", cwd):
        if task_id:
            dirs.append(root / ".aegis" / "gate-receipts" / task_id)
            dirs.append(root / ".aegis" / "dev-hub-evidence" / task_id)
        dirs.append(root / ".aegis" / "gate-receipts")
    seen, out = set(), []
    for d in dirs:
        s = str(d)
        if s not in seen and d.is_dir():
            seen.add(s)
            out.append(d)
    return out


def _has_valid_receipt(dirs, kind, task_id):
    for directory in dirs:
        for path in sorted(directory.glob("*.json")):
            try:
                rec = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError, UnicodeError):
                continue
            if not isinstance(rec, dict):
                continue
            if kind == "handoff":
                if rec.get("phase") != "before_create":
                    continue
                if rec.get("outcome") not in ("READY", "CONTINUE_WITH_WARNINGS"):
                    continue
                if rec.get("errors"):
                    continue
                if task_id and rec.get("source_task_number") and rec.get("source_task_number") != task_id:
                    continue
                return True
            if kind == "evidence":
                if rec.get("outcome") != "READY" or rec.get("errors"):
                    continue
                # Distinguish evidence/manifest receipts from handoff receipts.
                if "phase" in rec:
                    continue
                if task_id and rec.get("task_number") and rec.get("task_number") != task_id:
                    continue
                return True
    return False


def gate_mcp(tool, data, cwd, scope_state):
    m = DEV_HUB_WRITE_MCP.match(tool)
    if not m:
        return 0
    scope_state["in_scope"] = True
    action = m.group(1)
    task_id = _extract_task_id(action, data)
    dirs = _receipt_dirs(cwd, task_id)
    if action == "create_task":
        if _has_valid_receipt(dirs, "handoff", task_id):
            return 0
        hint = f".aegis/gate-receipts/{task_id}/before-create-result.json" if task_id else ".aegis/gate-receipts/before-create-result.json"
        return deny(
            f"调用 Dev Hub {action} 前缺少通过的 check_handoff.py 回执；"
            f"请先运行 check_handoff.py <task-handoff.json> --output {hint} 并确认 outcome 为 READY。"
        )
    if action in EVIDENCE_WRITE_TOOLS:
        if _has_valid_receipt(dirs, "evidence", task_id):
            return 0
        hint = f".aegis/gate-receipts/{task_id}/evidence-result.json" if task_id else ".aegis/gate-receipts/evidence-result.json"
        return deny(
            f"调用 Dev Hub {action} 前缺少通过的门禁校验回执（READY）；"
            f"请先运行 scripts/gate/check_evidence.py <正文> --for-write --evidence <证据清单> --output {hint}。"
        )
    return 0


def main():
    scope_state = {"in_scope": False}
    try:
        for stream in (sys.stdin, sys.stdout):
            if hasattr(stream, "reconfigure"):
                stream.reconfigure(encoding="utf-8")
        try:
            payload = json.load(sys.stdin)
        except (ValueError, OSError, UnicodeError) as exc:
            print(f"Aegis guard skipped: {type(exc).__name__}", file=sys.stderr)
            return 0
        if not isinstance(payload, dict) or payload.get("hook_event_name") != "PreToolUse":
            return 0
        tool = payload.get("tool_name") or ""
        data = payload.get("tool_input") or {}
        if not isinstance(data, dict):
            data = {}
        cwd = payload.get("cwd") or os.getcwd()
        if tool in ("Write", "Edit", "MultiEdit"):
            return gate_file_tool(tool, data, cwd, scope_state)
        if tool == "Bash":
            return gate_bash(data, scope_state)
        if tool.startswith("mcp__"):
            return gate_mcp(tool, data, cwd, scope_state)
        return 0
    except Exception as exc:
        if scope_state["in_scope"]:
            return deny(f"Aegis 门禁内部异常（已按安全策略阻断）：{type(exc).__name__}: {exc}")
        print(f"Aegis guard skipped: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
