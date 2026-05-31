#!/usr/bin/env bash
# Stop: 任务完成 macOS 通知
osascript -e 'display notification "Task completed" with title "Claude Code | Aegis Platform"' 2>/dev/null || true
