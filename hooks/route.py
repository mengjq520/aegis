#!/usr/bin/env python3
"""Inject Aegis routing guidance through Claude Code's native UserPromptSubmit hook."""
import json
import os
import sys

ROUTING_CONTEXT = """<EXTREMELY_IMPORTANT>
你装有 aegis。满足下面任一条件时，先调用 aegis-mode 技能并按其指示执行：

- 任务带有 Dev Hub 任务号或故事号，或要求需求理解、需求编号、方案设计、REL-03、关联任务
- 涉及多个文件，或改动了被其他文件调用的签名
- 涉及设计或架构选择
- 原因未知的缺陷，或性能问题

范围明确的小任务（单文件的局部改动、提问、一行修改）直接做，并在真实产物上验证。

用户指令（CLAUDE.md、AGENTS.md、当前请求）优先。
</EXTREMELY_IMPORTANT>"""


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

    if payload.get("hook_event_name") != "UserPromptSubmit":
        return 0

    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "UserPromptSubmit",
            "additionalContext": ROUTING_CONTEXT
        }
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
