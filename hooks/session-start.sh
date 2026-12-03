#!/bin/sh
# 会话开始时只注入一小段路由提示，不加载完整的 aegis-mode。
# 路由器约 8k token，只有任务命中下面的条件时才由模型按需调用技能。
# 设置 AEGIS_SESSION_HOOK=off 可关闭注入。
set -eu
[ "${AEGIS_SESSION_HOOK:-}" != off ] || exit 0
root="${CLAUDE_PLUGIN_ROOT:-$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)}"
cat "$root/hooks/session-start-context.md"
