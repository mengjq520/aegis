#!/usr/bin/env bash
# aegis 钩子统一入口。hooks.json 里的每条钩子都调用：hooks.sh <子命令>
#   session-start  会话开始时注入一小段路由提示（AEGIS_SESSION_HOOK=off 可关闭）
#   bootstrap      准备 graphify 环境（安装依赖、解压 graph.json.gz）
#   query          读取 stdin 的 UserPromptSubmit JSON，按提示词查询知识图谱并注入上下文
# 也可被 source（如 bin/graphify），此时只加载函数，不执行子命令。
set -euo pipefail

# 会话开始时只注入一小段路由提示，不加载完整的 aegis-mode。
# 路由器约 8k token，只有任务命中下面的条件时才由模型按需调用技能。
session_start() {
  [ "${AEGIS_SESSION_HOOK:-}" != off ] || return 0
  cat <<'AEGIS_CONTEXT'
<EXTREMELY_IMPORTANT>
你装有 aegis。满足下面任一条件时，先调用 `aegis:aegis-mode` 技能并按其指示执行：

- 任务带有 Dev Hub 任务号或故事号，或要求需求理解、需求编号、方案设计、REL-03、关联任务
- 涉及多个文件，或改动了被其他文件调用的签名
- 涉及设计或架构选择
- 原因未知的缺陷，或性能问题

范围明确的小任务（单文件的局部改动、提问、一行修改）直接做，并在真实产物上验证。

用户指令（CLAUDE.md、AGENTS.md、当前请求）优先。
</EXTREMELY_IMPORTANT>
AEGIS_CONTEXT
}

# 统一 graphify 输出目录为 .claude/graphify（去掉默认 graphify-out 命名）
graphify_env() {
  cd "$(git rev-parse --show-toplevel 2>/dev/null || pwd)" 2>/dev/null || true
  if [[ -f .claude/graphify.env ]]; then
    # shellcheck disable=SC1091
    set -a
    source .claude/graphify.env
    set +a
  fi
  export GRAPHIFY_OUT="${GRAPHIFY_OUT:-.claude/graphify}"
}

graphify_bootstrap() {
  mkdir -p "$GRAPHIFY_OUT"

  PYTHON="python3"
  if ! "$PYTHON" -c "import graphify" 2>/dev/null; then
    "$PYTHON" -m pip install graphifyy -q 2>/dev/null \
      || "$PYTHON" -m pip install graphifyy -q --break-system-packages 2>/dev/null \
      || true
  fi

  if [[ ! -f "$GRAPHIFY_OUT/graph.json" && -f "$GRAPHIFY_OUT/graph.json.gz" ]]; then
    gunzip -kf "$GRAPHIFY_OUT/graph.json.gz" 2>/dev/null || gzip -dk "$GRAPHIFY_OUT/graph.json.gz" 2>/dev/null || true
  fi
}

graphify_query() {
  local graph="${GRAPHIFY_OUT}/graph.json"
  [[ -f "$graph" ]] || return 0

  python3 -c '
import json
import re
import shutil
import subprocess
import sys

try:
    prompt = json.load(sys.stdin).get("prompt", "")
except (ValueError, AttributeError):
    sys.exit(0)

if not isinstance(prompt, str) or re.match(r"^/[A-Za-z]", prompt):
    sys.exit(0)
if len("".join(prompt.split())) < 6:
    sys.exit(0)

binary = shutil.which("graphify")
if not binary:
    sys.exit(0)

graph = sys.argv[1]

def lookup(args, seconds):
    try:
        result = subprocess.run(
            [binary, *args, "--graph", graph],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            text=True, timeout=seconds, check=True,
        )
    except (OSError, subprocess.SubprocessError, UnicodeError):
        return ""
    return result.stdout.strip()

sections = []
result = lookup(["query", prompt, "--budget", "2000"], 16)
if result:
    sections.append("Graphify query\n" + result)

symbol = re.search(r"[A-Z][a-zA-Z0-9]{2,}", prompt)
if symbol:
    result = lookup(["explain", symbol.group()], 7)
    if result:
        sections.append("Graphify explain\n" + "\n".join(result.splitlines()[:25]))

if sections:
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "UserPromptSubmit",
        "additionalContext": "\n\n".join(sections),
    }}, ensure_ascii=False))
' "$graph"
}

main() {
  case "${1:-}" in
    session-start)
      session_start
      ;;
    bootstrap|query)
      if [[ -n "${CLAUDE_PROJECT_DIR:-}" ]]; then
        cd "$CLAUDE_PROJECT_DIR" || exit 0
      fi
      graphify_env
      "graphify_$1"
      ;;
    *)
      exit 2
      ;;
  esac
}

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
  main "$@"
fi
