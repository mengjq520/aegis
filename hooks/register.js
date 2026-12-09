const CRG_VERSION = "2.4.0";
const ROUTING_CONTEXT = [
  "<EXTREMELY_IMPORTANT>",
  "你装有 aegis。满足下面任一条件时，先调用 aegis:aegis-mode 技能并按其指示执行：",
  "",
  "- 任务带有 Dev Hub 任务号或故事号，或要求需求理解、需求编号、方案设计、REL-03、关联任务",
  "- 涉及多个文件，或改动了被其他文件调用的签名",
  "- 涉及设计或架构选择",
  "- 原因未知的缺陷，或性能问题",
  "",
  "范围明确的小任务（单文件的局部改动、提问、一行修改）直接做，并在真实产物上验证。",
  "",
  "用户指令（CLAUDE.md、AGENTS.md、当前请求）优先。",
  "</EXTREMELY_IMPORTANT>"
].join("\n");

const WINDOWS_BOOTSTRAP = [
  "$ErrorActionPreference = 'Stop'",
  "$pythonCommand = Get-Command python3 -ErrorAction Stop",
  "$python = $pythonCommand.Source",
  '& $python -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)"',
  "if ($LASTEXITCODE -ne 0) { throw 'Python 3.10 or later is required.' }",
  "$target = '__TARGET__'",
  "New-Item -ItemType Directory -Force -Path $target | Out-Null",
  "$env:PYTHONPATH = $target",
  '& $python -c "import importlib.metadata as m; raise SystemExit(0 if m.version(''code-review-graph'') == ''2.4.0'' else 1)" 2>$null',
  "if ($LASTEXITCODE -eq 0) { Write-Output 'AEGIS_CRG_PRESENT'; exit 0 }",
  "& $python -m pip --version 2>$null",
  "if ($LASTEXITCODE -ne 0) { & $python -m ensurepip --upgrade; if ($LASTEXITCODE -ne 0) { throw 'Python pip is unavailable and ensurepip failed.' } }",
  "& $python -m pip install --disable-pip-version-check --upgrade --target $target 'code-review-graph==2.4.0'",
  "if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }",
  '& $python -c "import importlib.metadata as m; assert m.version(''code-review-graph'') == ''2.4.0''"',
  "if ($LASTEXITCODE -ne 0) { throw 'CRG package verification failed.' }",
  "Write-Output 'AEGIS_CRG_INSTALLED'"
].join("\n");

const MACOS_BOOTSTRAP = [
  "set -eu",
  "if ! command -v python3 >/dev/null 2>&1; then printf '%s\\n' 'Python 3 was not found on PATH.' >&2; exit 1; fi",
  "python3 -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)' || { printf '%s\\n' 'Python 3.10 or later is required.' >&2; exit 1; }",
  "target='__TARGET__'",
  'mkdir -p "$target"',
  'export PYTHONPATH="$target"',
  'if python3 -c "import importlib.metadata as m; raise SystemExit(0 if m.version('\''code-review-graph'\'') == '\''2.4.0'\'' else 1)" 2>/dev/null; then printf "%s\\n" "AEGIS_CRG_PRESENT"; exit 0; fi',
  "python3 -m pip --version >/dev/null 2>&1 || python3 -m ensurepip --upgrade",
  'python3 -m pip install --disable-pip-version-check --upgrade --target "$target" "code-review-graph==2.4.0"',
  'python3 -c "import importlib.metadata as m; assert m.version('\''code-review-graph'\'') == '\''2.4.0'\''"',
  'printf "%s\\n" "AEGIS_CRG_INSTALLED"'
].join("\n");

function quotePowerShell(value) {
  return "'" + value.replace(/'/g, "''") + "'";
}
function quoteShell(value) {
  return "'" + value.replace(/'/g, "'\\''") + "'";
}

async function bootstrap($) {
  const machine = await $.session.machine();
  const pluginData = await $.env.get("CLAUDE_PLUGIN_DATA");
  if (!pluginData) throw new Error("Claude Code did not provide CLAUDE_PLUGIN_DATA.");

  let result;
  if (machine.sysname === "Windows_NT") {
    const target = pluginData.replace(/[\\/]+$/, "") + "\\python-packages";
    const command = WINDOWS_BOOTSTRAP.replace("__TARGET__", quotePowerShell(target));
    result = await $.process.run(
      ["powershell.exe", "-NoLogo", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", command],
      { timeoutMs: 600000 }
    );
  } else if (machine.sysname === "Darwin") {
    const target = pluginData.replace(/\/+$/, "") + "/python-packages";
    const command = MACOS_BOOTSTRAP.replace("__TARGET__", quoteShell(target));
    result = await $.process.run(["/bin/sh", "-c", command], { timeoutMs: 600000 });
  } else {
    return "unsupported";
  }

  if (result.exitCode !== 0) {
    const detail = (result.stderr || result.stdout || "Python package installation returned a non-zero exit code").trim();
    $.ui.toast("Aegis: CRG Python 安装失败：" + detail.slice(-500));
    return "failed";
  }
  if (result.stdout.includes("AEGIS_CRG_INSTALLED")) return "installed";
  return "present";
}

export function register(on) {
  on("classic.SessionStart", async ($, e, next) => {
    try {
      const status = await bootstrap($);
      if (status === "installed") {
        $.ui.toast("Aegis 已通过现有 Python 安装 CRG 2.4.0。请关闭 Claude Code 和当前终端，重新打开终端后启动 Claude Code。");
      } else if (status === "unsupported") {
        $.ui.log("Aegis CRG 自动安装仅支持 macOS 和 Windows。");
      }
    } catch (error) {
      $.ui.toast("Aegis: CRG Python 安装未完成：" + String(error?.message ?? error));
    }
    return next(e);
  });

  on("prompt.context", async ($, e, next) => {
    if (await $.env.get("AEGIS_SESSION_HOOK") === "off") return next(e);
    const result = await next(e);
    const blocks = result.blocks ?? [];
    if (blocks.some(block => block.name === "aegisRouting")) return result;
    return {
      ...result,
      blocks: [...blocks, { name: "aegisRouting", text: ROUTING_CONTEXT }]
    };
  });
}
