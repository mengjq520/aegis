#!/usr/bin/env python3
"""Block direct git commit commands through Claude Code's native PreToolUse hook."""
import json
import re
import shlex
import sys

ENV_ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=.*$")
GIT_GLOBAL_OPTIONS_WITH_VALUE = {
    "-C", "-c", "--git-dir", "--work-tree", "--namespace",
    "--super-prefix", "--config-env", "--exec-path",
}
SHELL_WRAPPERS = {"command", "exec", "nohup", "time", "builtin"}


def _split_shell_segments(command: str) -> list[list[str]]:
    lexer = shlex.shlex(command, posix=True, punctuation_chars=";&|()")
    lexer.whitespace_split = True
    tokens = list(lexer)
    segments: list[list[str]] = []
    current: list[str] = []
    for token in tokens:
        if token and all(ch in ";&|()" for ch in token):
            if current:
                segments.append(current)
                current = []
        else:
            current.append(token)
    if current:
        segments.append(current)
    return segments


def _is_git_commit_segment(tokens: list[str]) -> bool:
    index = 0
    while index < len(tokens) and ENV_ASSIGNMENT.match(tokens[index]):
        index += 1

    while index < len(tokens) and tokens[index] in SHELL_WRAPPERS:
        index += 1
        while index < len(tokens) and tokens[index].startswith("-"):
            index += 1

    if index >= len(tokens) or tokens[index].rsplit("/", 1)[-1].lower() not in {"git", "git.exe"}:
        return False
    index += 1

    while index < len(tokens):
        option = tokens[index]
        if option == "--":
            index += 1
            break
        if option in GIT_GLOBAL_OPTIONS_WITH_VALUE:
            index += 2
            continue
        if any(option.startswith(prefix + "=") for prefix in GIT_GLOBAL_OPTIONS_WITH_VALUE if prefix.startswith("--")):
            index += 1
            continue
        if option.startswith("-") and option != "-":
            index += 1
            continue
        break

    return index < len(tokens) and tokens[index] == "commit"


def is_direct_git_commit(command: str, depth: int = 0) -> bool:
    if depth > 8:
        return False
    try:
        segments = _split_shell_segments(command)
    except ValueError:
        return bool(re.search(r"(?:^|[\s;&|])git(?:\.exe)?\s+(?:-[^\s]+\s+)*commit(?:\s|$)", command))

    if any(_is_git_commit_segment(segment) for segment in segments):
        return True

    # Inspect explicit command substitutions, not harmless quoted prose.
    substitutions = re.findall(r"\$\((.*?)\)|\x60([^\x60]*)\x60", command, flags=re.S)
    return any(is_direct_git_commit(inner or backtick, depth + 1) for inner, backtick in substitutions)


def main() -> int:
    # Claude Code sends JSON over UTF-8 pipes on every platform. Windows
    # console defaults may use a legacy code page, so pin both streams.
    for stream in (sys.stdin, sys.stdout):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, OSError):
        return 0

    tool_input = payload.get("tool_input")
    command = tool_input.get("command", "") if isinstance(tool_input, dict) else ""
    if not isinstance(command, str) or not is_direct_git_commit(command):
        return 0

    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": (
                "Aegis 禁止直接执行 git commit。请调用 git-commit Skill，"
                "使用公司提交模板及其提交脚本。"
            )
        }
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
