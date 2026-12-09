#!/usr/bin/env bash
# 检测并输出可用的 Python 解释器路径，写入 graphify-out/.graphify_python。
# 若 graphify 未安装则自动安装（uv tool / pipx / pip 三种回退路径）。
# 同时写入 graphify-out/.graphify_root 记录扫描根目录。
# 用法：bash scripts/resolve_python.sh <input_path>
set -euo pipefail

INPUT_PATH="${1:-.}"

mkdir -p graphify-out

PYTHON=""
GRAPHIFY_BIN=$(which graphify 2>/dev/null || true)

# 1. uv tool 安装 — 现代 Mac/Linux 最可靠
if [ -z "$PYTHON" ] && command -v uv >/dev/null 2>&1; then
    _UV_PY=$(uv tool run graphifyy python -c "import sys; print(sys.executable)" 2>/dev/null || true)
    if [ -n "$_UV_PY" ]; then
        PYTHON="$_UV_PY"
    fi
fi

# 2. 从 graphify 二进制读取 shebang（pipx 和直接 pip 安装）
if [ -z "$PYTHON" ] && [ -n "$GRAPHIFY_BIN" ]; then
    _SHEBANG=$(head -1 "$GRAPHIFY_BIN" | tr -d '#!')
    case "$_SHEBANG" in
        *[!a-zA-Z0-9/_.@-]*) ;;
        *) "$_SHEBANG" -c "import graphify" 2>/dev/null && PYTHON="$_SHEBANG" ;;
    esac
fi

# 3. 回退到 python3
if [ -z "$PYTHON" ]; then
    PYTHON="python3"
fi

# 如果 graphify 未安装，则自动安装
if ! "$PYTHON" -c "import graphify" 2>/dev/null; then
    if command -v uv >/dev/null 2>&1; then
        uv tool install --upgrade graphifyy -q 2>&1 | tail -3
        _UV_PY=$(uv tool run graphifyy python -c "import sys; print(sys.executable)" 2>/dev/null || true)
        if [ -n "$_UV_PY" ]; then
            PYTHON="$_UV_PY"
        fi
    else
        "$PYTHON" -m pip install graphifyy -q 2>/dev/null \
          || "$PYTHON" -m pip install graphifyy -q --break-system-packages 2>&1 | tail -3
    fi
fi

# 写入解释器路径（跨调用持久化）
"$PYTHON" -c "import sys; open('graphify-out/.graphify_python', 'w', encoding='utf-8').write(sys.executable)"

# 记录扫描根目录
echo "$(cd "$INPUT_PATH" && pwd)" > graphify-out/.graphify_root
