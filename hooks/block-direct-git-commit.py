#!/usr/bin/env python3
"""Block direct git commit commands; the approved template script remains usable."""
import json
import re
import sys

GIT_COMMIT = re.compile(
    r"""(?:^|[;&|]\s*)(?:[A-Za-z_][A-Za-z0-9_]*=[^\s]+\s+)*(?:command\s+)?git(?:\s+(?:-C|-c)\s+[^\s]+|\s+--[\w-]+=[^\s]+|\s+-[^\s]+)*\s+commit(?:\s|$)"""
)


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, OSError):
        return 0

    tool_input = payload.get("tool_input")
    command = tool_input.get("command", "") if isinstance(tool_input, dict) else ""
    if not isinstance(command, str) or not GIT_COMMIT.search(command):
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
