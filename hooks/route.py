#!/usr/bin/env python3
"""Inject Aegis routing guidance through Claude Code's native SessionStart hook."""
import json
import os
import sys

ROUTING_CONTEXT = """处理任务时先进入项目基础路由 .claude/skills/aegis-mode/SKILL.md。
按当前请求重新选择适用步骤，遵守用户指令与项目权限。"""


def main() -> int:
    # Claude Code sends JSON over UTF-8 pipes on every platform. Windows
    # console defaults may use a legacy code page, so pin both streams.
    for stream in (sys.stdin, sys.stdout):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    if os.environ.get("AEGIS_SESSION_HOOK", "").lower() == "off":
        return 0

    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, OSError):
        return 0

    if not isinstance(payload, dict) or payload.get("hook_event_name") != "SessionStart":
        return 0

    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "SessionStart",
            "additionalContext": ROUTING_CONTEXT
        }
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
