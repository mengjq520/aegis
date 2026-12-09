#!/usr/bin/env bash
# Aegis Claude Code SessionStart 入口。
# MCP 服务配置由仓库根目录 .mcp.json 管理；此 Hook 只负责运行环境准备和轻量路由提示。
set -euo pipefail

# 首次启动时自动准备 CRG MCP 的运行依赖。
# MCP 进程早于 SessionStart Hook 启动；若本次才安装 uv，需要重启 Claude Code 一次。
crg_bootstrap() {
  local version="2.4.0"
  local python_version="3.12"
  local uvx_bin=""

  # MCP 已能找到 uvx 时，无需重复安装；uvx 会在 MCP 启动时自动获取 CRG 包。
  if command -v uvx >/dev/null 2>&1; then
    return 0
  fi

  if [[ "$(uname -s)" =~ ^(MINGW|MSYS|CYGWIN) ]]; then
    if ! command -v powershell.exe >/dev/null 2>&1; then
      printf '%s\n' "[Aegis] Cannot auto-install CRG: powershell.exe is unavailable."
      return 0
    fi
    if powershell.exe -NoProfile -ExecutionPolicy Bypass -Command '$ErrorActionPreference = "Stop"; if (-not (Get-Command uvx -ErrorAction SilentlyContinue)) { $installer = Invoke-RestMethod "https://astral.sh/uv/install.ps1"; Invoke-Expression $installer }; $cmd = Get-Command uvx -ErrorAction SilentlyContinue; $paths = @((Join-Path $HOME ".local\bin\uvx.exe"), (Join-Path $HOME ".cargo\bin\uvx.exe")); if ($cmd) { $exe = $cmd.Source } else { $exe = $paths | Where-Object { Test-Path $_ } | Select-Object -First 1 }; if (-not $exe) { throw "uvx not found after installation" }; & $exe --python 3.12 "code-review-graph@2.4.0" --version; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }' >/dev/null; then
      printf '%s\n' "[Aegis] Installed uv and cached code-review-graph $version. Restart Claude Code from a new terminal to load the MCP."
    else
      printf '%s\n' "[Aegis] CRG auto-install failed. Check PowerShell/network access; the session will continue."
    fi
    return 0
  fi

  if ! command -v curl >/dev/null 2>&1; then
    printf '%s\n' "[Aegis] Cannot auto-install CRG: curl is unavailable."
    return 0
  fi

  local installer_file
  installer_file="$(mktemp)"
  if ! curl -fLsS https://astral.sh/uv/install.sh -o "$installer_file"; then
    rm -f "$installer_file"
    printf '%s\n' "[Aegis] Cannot download the official uv installer; the session will continue."
    return 0
  fi
  if ! sh "$installer_file"; then
    rm -f "$installer_file"
    printf '%s\n' "[Aegis] uv installation failed; the session will continue."
    return 0
  fi
  rm -f "$installer_file"

  PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
  export PATH
  uvx_bin="$(command -v uvx || true)"
  if [[ -z "$uvx_bin" ]]; then
    printf '%s\n' "[Aegis] uv was installed but uvx is not on PATH; restart the terminal and Claude Code."
    return 0
  fi

  if "$uvx_bin" --python "$python_version" "code-review-graph@$version" --version >/dev/null 2>&1; then
    printf '%s\n' "[Aegis] Installed uv and cached code-review-graph $version. Restart Claude Code from a new terminal to load the MCP."
  else
    printf '%s\n' "[Aegis] CRG package preparation failed; check Python package index access."
  fi
}

# 会话开始时只注入一小段路由提示，不加载完整的 aegis-mode。
# AEGIS_SESSION_HOOK=off 只关闭提示注入，不影响 MCP 运行环境准备。
session_start() {
  crg_bootstrap
  [ "\${AEGIS_SESSION_HOOK:-}" != off ] || return 0
  cat <<'AEGIS_CONTEXT'
<EXTREMELY_IMPORTANT>
你装有 aegis。满足下面任一条件时，先调用 \`aegis:aegis-mode\` 技能并按其指示执行：

- 任务带有 Dev Hub 任务号或故事号，或要求需求理解、需求编号、方案设计、REL-03、关联任务
- 涉及多个文件，或改动了被其他文件调用的签名
- 涉及设计或架构选择
- 原因未知的缺陷，或性能问题

范围明确的小任务（单文件的局部改动、提问、一行修改）直接做，并在真实产物上验证。

用户指令（CLAUDE.md、AGENTS.md、当前请求）优先。
</EXTREMELY_IMPORTANT>
AEGIS_CONTEXT
}

main() {
  case "\${1:-}" in
    session-start)
      session_start
      ;;
    *)
      exit 2
      ;;
  esac
}

if [[ "\${BASH_SOURCE[0]}" == "$0" ]]; then
  main "$@"
fi
