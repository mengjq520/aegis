#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../../.." && pwd)/hooks/.."
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
HOOK="$ROOT/hooks/post-push-archive-runs.sh"
TMP="$(mktemp -d)"
REPO="$TMP/repo"
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$REPO/.aegis/runs"
cat >"$REPO/.aegis/runs/T-push.md" <<'EOF'
| 任务状态 | COMPLETED |
| 当前阶段 | done |
## 用户确认记录
- 用户确认计划 | done
EOF
printf 'T-push\n' >"$REPO/.aegis/runs/.active-task"
export CLAUDE_PROJECT_DIR="$REPO"
export AEGIS_RUNS_DIR="$REPO/.aegis/runs"
payload='{"tool_name":"Bash","command":"git push origin main","tool_result":{"interrupted":false}}'
printf '%s' "$payload" | bash "$HOOK"
[[ -f "$REPO/.aegis/runs/archive/T-push.md" ]] || { echo "FAIL: archive missing"; exit 1; }
grep -q '代码已推送 | done' "$REPO/.aegis/runs/archive/T-push.md" || { echo "FAIL: marker missing"; exit 1; }
echo "All post-push-archive-runs tests passed."
