#!/usr/bin/env python3
"""Inject Aegis routing guidance through Claude Code's native UserPromptSubmit hook."""
import json
import os
import sys

ROUTING_CONTEXT = """<EXTREMELY_IMPORTANT>
你装有 aegis。任务不是单文件局部改动、提问或一行修改时，先调用 aegis-mode 技能并按其指示执行。具体判定条件见该技能的「适用范围」，用户指令（CLAUDE.md、AGENTS.md、当前请求）优先。
</EXTREMELY_IMPORTANT>"""


def main() -> int:
    try:
        # Claude Code sends JSON over UTF-8 pipes on every platform. Windows
        # console defaults may use a legacy code page, so pin both streams.
        for stream in (sys.stdin, sys.stdout):
            if hasattr(stream, "reconfigure"):
                stream.reconfigure(encoding="utf-8")

        if os.environ.get("AEGIS_SESSION_HOOK", "").lower() == "off":
            return 0

        try:
            payload = json.load(sys.stdin)
        except (ValueError, OSError, UnicodeError) as exc:
            print(f"Aegis routing skipped: {type(exc).__name__}", file=sys.stderr)
            return 0

        if not isinstance(payload, dict):
            print("Aegis routing skipped: expected a JSON object", file=sys.stderr)
            return 0

        if payload.get("hook_event_name") != "UserPromptSubmit":
            return 0

        print(json.dumps({
            "hookSpecificOutput": {
                "hookEventName": "UserPromptSubmit",
                "additionalContext": ROUTING_CONTEXT
            }
        }, ensure_ascii=False))
        return 0
    except Exception as exc:
        print(f"Aegis routing skipped: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
