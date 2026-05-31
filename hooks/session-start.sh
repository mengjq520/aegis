#!/usr/bin/env bash
# SessionStart: show Aegis repo status
set -euo pipefail

cd "$(git rev-parse --show-toplevel 2>/dev/null || pwd)" 2>/dev/null || true

BRANCH=$(git branch --show-current 2>/dev/null || echo "—")
CHANGES=$(git status --short 2>/dev/null | wc -l | xargs)
RECENT_COMMITS=$(git log -3 --pretty=format:'  • %h  %ar  %s' 2>/dev/null || echo "  (无提交记录)")

cat <<INFO
══════════════════════════════════════════════
📁 项目: $(basename "$PWD") (Aegis Platform)
🌿 分支: $BRANCH
📊 未提交改动: $CHANGES 个文件
──────────────────────────────────────────────
📜 最近 3 个 commit:
$RECENT_COMMITS
💡 策略: CLAUDE.md <policy id="aegis-platform-policy">
══════════════════════════════════════════════
INFO
