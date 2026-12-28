#!/usr/bin/env python3
"""Gate Dev Hub document writes and task handoff through PreToolUse.

Gated surfaces:
- requirements.md (in scope): check_understanding.py -> check_requirements.py -> check_trace.py
- technical-design.md (in scope): check_design.py
- task-handoff.json (in scope): check_handoff.py
- Bash: deny shell writes, overwrites, copies/moves, dd, and inline-script writes
  targeting in-scope gated files.
- Dev Hub create_task MCP tool: requires a READY check_handoff.py receipt.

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
DEV_HUB_HEADER = re.compile(r"^#\s*需求(?:澄清|规格说明书)|^-\s*需求编号[:：]", re.M)
DESIGN_HEADER = re.compile(r"^#\s*(?:概要|详细|架构)设计说明书", re.M)
DOCS_VERSION_DIR = re.compile(r"^V\d[0-9A-Za-z._-]*$")
DOCS_DESIGN_NAME = re.compile(r"^(?P<prod>[^-]+)-(?P<dtype>概要设计说明书|详细设计说明书|架构设计说明书)-(?P<req>.+)-(?P<sum>[^-]+)\.md$")
DOCS_REQ_NAME = re.compile(r"^(?P<prod>[^-]+)-需求(?:规格|分析)说明书-(?P<req>.+)-(?P<sum>[^-]+)\.md$")
DOCS_ARCHIVE_PATTERN = r"docs/(?:design|requirements)/[^\s'\"|;&()]*"
DOCS_SHELL_WRITE = re.compile(
    rf"(?:(?:\d?>\s*\||>>?|(?<!\d)1>>?|\btee\b(?:\s+-a)?)\s*['\"]?(?P<redirect>[^\s'\"|;&]*{DOCS_ARCHIVE_PATTERN}))"
    rf"|(?:\bsed\s+-i\S*\b[^|;&]*?(?P<sed>[^\s'\"|;&]*{DOCS_ARCHIVE_PATTERN}))"
    rf"|(?:\bperl\b[^|;&]*?-[a-zA-Z]*i[^|;&]*?(?P<perl_i>[^\s'\"|;&]*{DOCS_ARCHIVE_PATTERN}))"
    rf"|(?:\bdd\b[^|;&]*?\bof=['\"]?(?P<dd>[^\s'\"|;&]*{DOCS_ARCHIVE_PATTERN}))"
    rf"|(?:\b(?:truncate|sponge)\b[^|;&]*?(?P<trunc>[^\s'\"|;&]*{DOCS_ARCHIVE_PATTERN}))"
)
DOCS_ARCHIVE_IN_CMD = re.compile(rf"[^\s'\"|;&()]*{DOCS_ARCHIVE_PATTERN}")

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
DEV_HUB_CREATE_TASK_MCP = re.compile(r"^mcp__[^_]*dev[-_]?hub[^_]*__create_task$")


def validator_timeout():
    raw = os.environ.get("AEGIS_GUARD_TIMEOUT", "20")
    try:
        val = float(raw)
        return val if val > 0 else 20.0
    except ValueError:
        return 20.0


def path_in_scope(file_path):
    parts = Path(file_path).parts
    return any(p in SCOPE_DIRS for p in parts)


def docs_archive_target(file_path):
    """If file_path is under docs/design/... or docs/requirements/..., return (kind, rest_parts)."""
    parts = Path(file_path).parts
    for i in range(len(parts) - 1):
        if parts[i] == "docs" and parts[i + 1] in ("design", "requirements"):
            return parts[i + 1], parts[i + 2:]
    return None, ()


def docs_archive_path_problem(kind, rest_parts):
    if kind == "design":
        spec = "docs/design/<模块目录>/V<版本号>/<产品简称>-<文档类型>-<需求编号>-<功能简述>.md"
        name_re = DOCS_DESIGN_NAME
        script_hint = "skills/design-spec/scripts/archive_design.py"
    else:
        spec = "docs/requirements/<模块目录>/V<版本号>/<产品简称>-需求规格说明书-<需求编号>-<功能简述>.md"
        name_re = DOCS_REQ_NAME
        script_hint = "skills/requirements-spec/scripts/archive_requirements.py"
    if len(rest_parts) != 3:
        return (
            f"docs/{kind}/ 仅存放定稿归档产物，路径须严格符合 {spec}；"
            f"过程稿请写入 .aegis/work/，定稿后运行 {script_hint} 归档。"
        )
    mod_dir, ver_dir, fname = rest_parts
    if not mod_dir or not DOCS_VERSION_DIR.match(ver_dir) or fname in GATED_FILES or not name_re.match(fname):
        return (
            f"docs/{kind}/ 下路径或文件名不符合公司规范（应为 {spec}，版本目录以 V+版本号开头，禁止放过程稿）；"
            f"草稿请写入 .aegis/work/，定稿后运行 {script_hint} 归档。"
        )
    return None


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
    relative = Path(".aegis") / "work" / match.group(1) / "understanding.md"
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


def format_problem(content, *, allow_blocking=True):
    code, detail = run_temp(SPEC_SCRIPTS / "check_requirements.py", content)
    if code == 3 and not allow_blocking:
        return f"文档仍含「待确认（阻塞）」（退出码 3），仅允许保存在 .aegis/work/ 过程目录，禁止写入 docs/requirements/：\n{detail}"
    if code not in ((0, 3) if allow_blocking else (0,)):
        return f"requirements.md 未通过 check_requirements.py，先用 render_skeleton.py 生成骨架再按章节填写：\n{detail}"
    return None


def paired_requirements_path(file_path, cwd, req_num_hint=None):
    candidates = []
    if file_path:
        candidates.append(Path(file_path).parent / "requirements.md")
    if req_num_hint:
        for root in project_roots(file_path, cwd):
            candidates.append(root / ".aegis" / "work" / req_num_hint / "requirements.md")
    return next((c for c in candidates if c.is_file()), None)


def design_problem(content, file_path="", cwd="", *, allow_blocking=True, req_num_hint=None):
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory) / "technical-design.md"
        tmp.write_text(content, encoding="utf-8")
        code, detail = run_script(DESIGN_SCRIPTS / "check_design.py", [str(tmp)])
        if code == 3 and not allow_blocking:
            return f"文档仍含「待确认（阻塞）」（退出码 3），仅允许保存在 .aegis/work/ 过程目录，禁止写入 docs/design/：\n{detail}"
        if code not in ((0, 3) if allow_blocking else (0,)):
            return f"technical-design.md 未通过 check_design.py，请按对应设计模板修正：\n{detail}"
        if code == 0 and (DESIGN_SCRIPTS / "check_design_trace.py").is_file():
            req_path = paired_requirements_path(file_path, cwd, req_num_hint=req_num_hint)
            if req_path is not None:
                t_code, t_detail = run_script(DESIGN_SCRIPTS / "check_design_trace.py", [str(tmp), str(req_path)])
                if t_code == 1:
                    return f"设计文档未通过 check_design_trace.py（需求双向追溯）：\n{t_detail}"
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


def gate_design(tool, data, file_path, cwd, scope_state):
    if not DESIGN_SCRIPTS.is_dir():
        return deny(f"未安装 design-spec（{DESIGN_SCRIPTS}），不能写 technical-design.md")
    if tool == "Write":
        problem = design_problem(data.get("content", ""), file_path, cwd)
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
    if design_problem(original, file_path, cwd) is None:
        problem = design_problem(updated, file_path, cwd)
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


def gate_docs_archive(kind, rest_parts, tool, data, file_path, cwd, scope_state):
    scope_state["in_scope"] = True
    path_err = docs_archive_path_problem(kind, rest_parts)
    if path_err:
        return deny(path_err)
    if tool == "Write":
        content = data.get("content", "")
    else:
        original, read_err = read_utf8_for_edit(file_path, scope_state)
        if read_err:
            return deny(read_err)
        if original is None:
            return 0
        edits = data.get("edits") if tool == "MultiEdit" else [data]
        content = apply_edits(original, edits or [])
        if content is None:
            return 0
    if kind == "design":
        if not DESIGN_SCRIPTS.is_dir():
            return deny(f"未安装 design-spec（{DESIGN_SCRIPTS}），不能写 docs/design/")
        m_name = DOCS_DESIGN_NAME.match(rest_parts[2])
        req_hint = m_name.group("req") if m_name else None
        problem = design_problem(content, file_path, cwd, allow_blocking=False, req_num_hint=req_hint)
        return deny(problem) if problem else 0
    if not SPEC_SCRIPTS.is_dir():
        return deny(f"未安装 requirements-spec（{SPEC_SCRIPTS}），不能写 docs/requirements/")
    problem, understanding = check_understanding(content, file_path, cwd)
    problem = problem or format_problem(content, allow_blocking=False) or trace_problem(content, understanding)
    return deny(problem) if problem else 0


def gate_file_tool(tool, data, cwd, scope_state):
    file_path = data.get("file_path", "")
    archive_kind, archive_rest = docs_archive_target(file_path)
    if archive_kind:
        return gate_docs_archive(archive_kind, archive_rest, tool, data, file_path, cwd, scope_state)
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
        return gate_design(tool, data, file_path, cwd, scope_state)
    if name == "task-handoff.json":
        return gate_handoff(tool, data, file_path, scope_state)
    return 0


GIT_GLOBAL_VALUE_OPTS = {
    "-C", "-c", "--git-dir", "--work-tree", "--namespace", "--super-prefix", "--config-env",
}
SHELL_WRAPPERS = {"sh", "bash", "zsh", "dash", "ksh", "ash"}
INLINE_DANGEROUS_GIT = re.compile(
    r"(?:subprocess|os\.system|os\.popen|execSync|execFileSync|spawnSync|spawn|system|exec|qx|open3)"
    r"[^\n]{0,160}\bgit\b[^\n]{0,120}\b(?:push|commit|reset\s+--hard|clean\s+-[a-zA-Z]*f[a-zA-Z]*d|clean\s+-[a-zA-Z]*d[a-zA-Z]*f)\b"
)


def _split_shell_segments(command):
    """Split a shell command on &&, ||, ;, |, newline while preserving quotes."""
    segments, buf, sep_list = [], [], []
    quote = None
    i, n = 0, len(command)
    while i < n:
        ch = command[i]
        if quote == "'":
            buf.append(ch)
            if ch == "'":
                quote = None
            i += 1
            continue
        if ch == "\\" and i + 1 < n:
            buf.append(ch)
            buf.append(command[i + 1])
            i += 2
            continue
        if quote == '"':
            buf.append(ch)
            if ch == '"':
                quote = None
            i += 1
            continue
        if ch in ("'", '"'):
            quote = ch
            buf.append(ch)
            i += 1
            continue
        if command[i:i + 2] in ("&&", "||"):
            segments.append("".join(buf))
            sep_list.append(command[i:i + 2])
            buf = []
            i += 2
            continue
        if ch in (";", "|", "\n"):
            segments.append("".join(buf))
            sep_list.append(ch)
            buf = []
            i += 1
            continue
        buf.append(ch)
        i += 1
    segments.append("".join(buf))
    return segments, sep_list


def _tokenize(seg):
    try:
        return shlex.split(seg)
    except ValueError:
        return seg.split()


def _unwrap_tokens(tokens):
    """Strip leading env assignments and transparent command wrappers."""
    idx = 0
    while idx < len(tokens):
        tok = tokens[idx]
        if "=" in tok and not tok.startswith("-") and not tok.startswith("/"):
            idx += 1
            continue
        name = Path(tok).name
        if name == "env":
            idx += 1
            while idx < len(tokens):
                t = tokens[idx]
                if t in ("-u", "-C", "--chdir", "-S", "--split-string"):
                    idx += 2
                elif t.startswith("-") or ("=" in t and not t.startswith("/")):
                    idx += 1
                else:
                    break
            continue
        if name == "command":
            idx += 1
            while idx < len(tokens) and tokens[idx].startswith("-"):
                idx += 1
            continue
        if name == "sudo":
            idx += 1
            while idx < len(tokens) and tokens[idx].startswith("-"):
                t = tokens[idx]
                if t == "--":
                    idx += 1
                    break
                idx += 2 if t in ("-u", "-g", "-C", "-h", "-p", "-r", "-t", "-U") else 1
            continue
        if name in ("nohup", "time", "exec"):
            idx += 1
            continue
        if name == "nice":
            idx += 1
            if idx < len(tokens) and tokens[idx] == "-n":
                idx += 2
            elif idx < len(tokens) and tokens[idx].startswith("-"):
                idx += 1
            continue
        break
    return tokens[idx:]


def _check_git_tokens(args):
    """Return a denial reason if git args invoke push, commit, reset --hard, or clean -fd."""
    i, n = 0, len(args)
    while i < n:
        tok = args[i]
        if tok == "--":
            i += 1
            break
        if tok in GIT_GLOBAL_VALUE_OPTS:
            i += 2
            continue
        if tok.startswith("-"):
            i += 1
            continue
        break
    if i >= n:
        return None
    subcmd = args[i]
    rest = args[i + 1:]
    if subcmd == "push":
        return "禁止通过 Bash 执行 git push（含 -C/-c/包装命令变体）；Aegis 仅允许本地提交，推送由用户显式执行。"
    if subcmd == "commit":
        return "禁止直接执行裸 git commit（含 -C/-c/包装命令变体）；请使用 git-commit 技能脚本（git-commit.sh）完成带验证回执的提交。"
    if subcmd == "reset" and "--hard" in rest:
        return "禁止执行 git reset --hard（不可逆丢弃改动）。"
    if subcmd == "clean":
        short_flags, long_flags = set(), set()
        for t in rest:
            if t == "--":
                break
            if t.startswith("--"):
                long_flags.add(t)
            elif t.startswith("-") and len(t) > 1:
                short_flags.update(t[1:])
        if ("f" in short_flags or "--force" in long_flags) and "d" in short_flags:
            return "禁止执行 git clean -fd/-df（不可逆删除未跟踪目录）。"
    return None


def _check_rm_tokens(args):
    for t in args:
        if t == "--":
            break
        if t == "--recursive":
            return "禁止执行递归删除（rm --recursive）。"
        if t.startswith("-") and not t.startswith("--") and ("r" in t[1:] or "R" in t[1:]):
            return "禁止执行递归删除（rm -r/-R/-rf/-fr）。"
    return None


def _check_chmod_tokens(args):
    recursive, mode_777 = False, False
    for t in args:
        if t == "--":
            break
        if t == "--recursive" or (t.startswith("-") and not t.startswith("--") and "R" in t[1:]):
            recursive = True
        elif t in ("777", "0777"):
            mode_777 = True
    if recursive and mode_777:
        return "禁止执行 chmod -R 777。"
    return None


def dangerous_bash_reason(command, depth=0):
    """Parse Bash command segments (recursing into sh -c / bash -lc / eval) for prohibited commands."""
    if depth > 4 or not command or not command.strip():
        return None
    segments, seps = _split_shell_segments(command)
    parsed = []
    for seg in segments:
        seg = seg.strip()
        if not seg:
            parsed.append([])
            continue
        tokens = _unwrap_tokens(_tokenize(seg))
        parsed.append(tokens)

    # Check pipe-to-shell (curl/wget ... | sh/bash)
    for idx, sep in enumerate(seps):
        if sep != "|":
            continue
        left = parsed[idx]
        right = parsed[idx + 1] if idx + 1 < len(parsed) else []
        if left and right:
            left_cmd = Path(left[0]).name
            right_cmd = Path(right[0]).name
            if left_cmd in ("curl", "wget") and right_cmd in SHELL_WRAPPERS:
                return f"禁止将 {left_cmd} 输出直接管道交给 {right_cmd} 执行。"

    for tokens in parsed:
        if not tokens:
            continue
        cmd = Path(tokens[0]).name
        args = tokens[1:]
        if cmd == "git":
            reason = _check_git_tokens(args)
            if reason:
                return reason
        elif cmd == "rm":
            reason = _check_rm_tokens(args)
            if reason:
                return reason
        elif cmd == "chmod":
            reason = _check_chmod_tokens(args)
            if reason:
                return reason
        elif cmd == "eval" and args:
            reason = dangerous_bash_reason(" ".join(args), depth + 1)
            if reason:
                return reason
        elif cmd in SHELL_WRAPPERS:
            for j, tok in enumerate(args):
                if tok == "--":
                    break
                if tok.startswith("-") and not tok.startswith("--") and "c" in tok[1:]:
                    if j + 1 < len(args):
                        reason = dangerous_bash_reason(args[j + 1], depth + 1)
                        if reason:
                            return reason
                    break
        elif cmd in ("python", "python3", "node", "perl", "ruby"):
            if INLINE_DANGEROUS_GIT.search(" ".join(tokens)):
                return f"禁止通过 {cmd} 内联脚本绕过执行受限 Git 命令。"
    return None


def _copy_move_targets(command):
    """Extract destination paths from cp/mv/install commands targeting gated files."""
    targets = []
    segments, _ = _split_shell_segments(command)
    for seg in segments:
        seg = seg.strip()
        if not seg:
            continue
        tokens = _unwrap_tokens(_tokenize(seg))
        if not tokens:
            continue
        cmd = Path(tokens[0]).name
        if cmd not in ("cp", "mv", "install"):
            continue
        args = []
        skip_next = False
        target_dir = None
        for tok in tokens[1:]:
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
            if Path(dest).name in GATED_FILES or docs_archive_target(dest)[0]:
                targets.append(dest)
            else:
                for src in args[:-1]:
                    if Path(src).name in GATED_FILES:
                        targets.append(str(Path(dest) / Path(src).name))
    return targets


def gate_bash(data, scope_state):
    command = data.get("command", "")
    danger = dangerous_bash_reason(command)
    if danger:
        scope_state["in_scope"] = True
        return deny(danger)
    has_archive_dir = "docs/design/" in command or "docs/requirements/" in command
    if not any(name in command for name in GATED_FILES) and not has_archive_dir:
        return 0
    if has_archive_dir:
        doc_targets = []
        for m in DOCS_SHELL_WRITE.finditer(command):
            t = m.group("redirect") or m.group("sed") or m.group("perl_i") or m.group("dd") or m.group("trunc")
            if t:
                doc_targets.append(t)
        doc_targets.extend(t for t in _copy_move_targets(command) if docs_archive_target(t)[0])
        if doc_targets or (INLINE_INTERPRETER.search(command) and DOCS_ARCHIVE_IN_CMD.findall(command)):
            scope_state["in_scope"] = True
            return deny(
                "不要用 shell 重定向、cp/mv 或内联脚本直接写入 docs/design/ 或 docs/requirements/；"
                "定稿后请运行 archive_design.py 或 archive_requirements.py 归档（或使用受门禁保护的 Write/Edit）。"
            )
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


def _extract_task_id(data):
    for key in ("pre_task_number", "source_task_number", "story_num"):
        val = data.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return None


def _receipt_dirs(cwd, task_id):
    dirs = []
    env_dir = os.environ.get("AEGIS_GATE_RECEIPT_DIR")
    if env_dir:
        dirs.append(Path(env_dir))
    for root in project_roots("", cwd):
        if task_id:
            dirs.append(root / ".aegis" / "gate-receipts" / task_id)
            dirs.append(root / ".aegis" / "work" / task_id)
        dirs.append(root / ".aegis" / "gate-receipts")
    seen, out = set(), []
    for d in dirs:
        s = str(d)
        if s not in seen and d.is_dir():
            seen.add(s)
            out.append(d)
    return out


def _has_valid_handoff_receipt(dirs, task_id):
    for directory in dirs:
        for path in sorted(directory.glob("*.json")):
            try:
                rec = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError, UnicodeError):
                continue
            if not isinstance(rec, dict):
                continue
            if rec.get("phase") != "before_create":
                continue
            if rec.get("outcome") not in ("READY", "CONTINUE_WITH_WARNINGS"):
                continue
            if rec.get("errors"):
                continue
            if task_id and rec.get("source_task_number") and rec.get("source_task_number") != task_id:
                continue
            return True
    return False


def gate_mcp(tool, data, cwd, scope_state):
    if not DEV_HUB_CREATE_TASK_MCP.match(tool):
        return 0
    scope_state["in_scope"] = True
    task_id = _extract_task_id(data)
    dirs = _receipt_dirs(cwd, task_id)
    if _has_valid_handoff_receipt(dirs, task_id):
        return 0
    receipt_dir = f".aegis/gate-receipts/{task_id}" if task_id else ".aegis/gate-receipts"
    return deny(
        "调用 Dev Hub create_task 前缺少通过的 check_handoff.py 回执；"
        f"请先在 {receipt_dir}/task-handoff.json 整理临时交接数据并运行 "
        f"check_handoff.py {receipt_dir}/task-handoff.json --output {receipt_dir}/before-create-result.json 确认 outcome 为 READY。"
    )


def validate_staged(repo_top: Path) -> int:
    """统一出口门禁：供 git-commit.sh 校验暂存区受控文档，消除两处重复校验代码。"""
    repo_top = repo_top.resolve()
    staged = subprocess.check_output(
        ["git", "-C", str(repo_top), "diff", "--cached", "--name-only", "--diff-filter=ACMR"],
        text=True,
        encoding="utf-8",
        errors="replace",
    ).splitlines()
    errors = []
    for rel in staged:
        full_path = str(repo_top / rel)
        archive_kind, archive_rest = docs_archive_target(rel)
        name = Path(rel).name
        if not archive_kind and name not in GATED_FILES:
            continue
        raw = subprocess.check_output(["git", "-C", str(repo_top), "show", f":{rel}"])
        try:
            text = raw.decode("utf-8")
        except UnicodeError:
            if archive_kind or path_in_scope(rel):
                errors.append(f"{rel} 不是合法的 UTF-8 编码")
            continue
        if archive_kind:
            prob = docs_archive_path_problem(archive_kind, archive_rest)
            if not prob:
                if archive_kind == "design" and DESIGN_SCRIPTS.is_dir():
                    m_name = DOCS_DESIGN_NAME.match(archive_rest[2])
                    prob = design_problem(text, full_path, str(repo_top), allow_blocking=False, req_num_hint=m_name.group("req") if m_name else None)
                elif archive_kind == "requirements" and SPEC_SCRIPTS.is_dir():
                    prob, und = check_understanding(text, full_path, str(repo_top))
                    prob = prob or format_problem(text, allow_blocking=False) or trace_problem(text, und)
            if prob:
                errors.append(f"{rel}: {prob}")
            continue
        if not in_scope(rel, text):
            continue
        if name == "requirements.md" and SPEC_SCRIPTS.is_dir():
            prob, und = check_understanding(text, full_path, str(repo_top))
            prob = prob or format_problem(text) or trace_problem(text, und)
            if prob:
                errors.append(f"{rel}: {prob}")
        elif name == "technical-design.md" and DESIGN_SCRIPTS.is_dir():
            prob = design_problem(text, full_path, str(repo_top))
            if prob:
                errors.append(f"{rel}: {prob}")
        elif name == "task-handoff.json" and HANDOFF_SCRIPTS.is_dir():
            prob = handoff_problem(text)
            if prob:
                errors.append(f"{rel}: {prob}")
    if errors:
        print("错误: 暂存区包含未通过门禁校验的受控文档：", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return 1
    return 0


def main():
    if len(sys.argv) >= 2 and sys.argv[1] == "--validate-staged":
        repo = Path(sys.argv[2]) if len(sys.argv) >= 3 else Path.cwd()
        return validate_staged(repo)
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
