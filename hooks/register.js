const CRG_VERSION = "2.4.0";
const PYTHON_VERSION = "3.12";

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
].join("\\n");

const WINDOWS_BOOTSTRAP = [
  "$ErrorActionPreference = 'Stop'",
  "if (Get-Command uvx -ErrorAction SilentlyContinue) { Write-Output 'AEGIS_UVX_PRESENT'; exit 0 }",
  "$installer = Invoke-RestMethod 'https://astral.sh/uv/install.ps1'",
  "Invoke-Expression $installer",
  "$cmd = Get-Command uvx -ErrorAction SilentlyContinue",
  "$candidates = @((Join-Path $HOME '.local\\bin\\uvx.exe'), (Join-Path $HOME '.cargo\\bin\\uvx.exe'))",
  "if ($cmd) { $exe = $cmd.Source } else { $exe = $candidates | Where-Object { Test-Path $_ } | Select-Object -First 1 }",
  "if (-not $exe) { throw 'uvx was not found after installing uv' }",
  "& $exe --python 3.12 'code-review-graph@2.4.0' --version | Out-Null",
  "if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }",
  "Write-Output 'AEGIS_CRG_INSTALLED'"
].join("\\n");

const MACOS_BOOTSTRAP = [
  "set -eu",
  "if command -v uvx >/dev/null 2>&1; then printf '%s\\n' 'AEGIS_UVX_PRESENT'; exit 0; fi",
  "installer_file=\\"$(mktemp)\\"",
  "trap 'rm -f \\"$installer_file\\"' EXIT HUP INT TERM",
  "curl -fLsS https://astral.sh/uv/install.sh -o \\"$installer_file\\"",
  "sh \\"$installer_file\\"",
  "PATH=\\"$HOME/.local/bin:$HOME/.cargo/bin:$PATH\\"",
  "export PATH",
  "uvx_bin=\\"$(command -v uvx || true)\\"",
  "if [ -z \\"$uvx_bin\\" ]; then for candidate in \\"$HOME/.local/bin/uvx\\" \\"$HOME/.cargo/bin/uvx\\"; do if [ -x \\"$candidate\\" ]; then uvx_bin=\\"$candidate\\"; break; fi; done; fi",
  "if [ -z \\"$uvx_bin\\" ]; then printf '%s\\n' 'uvx was not found after installing uv' >&2; exit 1; fi",
  "\\"$uvx_bin\\" --python 3.12 'code-review-graph@2.4.0' --version >/dev/null",
  "printf '%s\\n' 'AEGIS_CRG_INSTALLED'"
].join("\\n");

async function bootstrap($) {
  const machine = await $.session.machine();
  let result;
  if (machine.sysname === "Windows_NT") {
    result = await $.process.run(
      ["powershell.exe", "-NoLogo", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", WINDOWS_BOOTSTRAP],
      { timeoutMs: 600000 }
    );
  } else if (machine.sysname === "Darwin") {
    result = await $.process.run(["/bin/sh", "-c", MACOS_BOOTSTRAP], { timeoutMs: 600000 });
  } else {
    return "unsupported";
  }

  if (result.exitCode !== 0) {
    const detail = (result.stderr || result.stdout || "installer returned a non-zero exit code").trim();
    $.ui.toast("Aegis: CRG 自动准备失败：" + detail.slice(-400));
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
        $.ui.toast("Aegis 已准备好 CRG MCP。请重启 Claude Code，使 MCP 加载新安装的 uvx。");
      } else if (status === "unsupported") {
        $.ui.log("Aegis CRG 自动安装仅支持 macOS 和 Windows。");
      }
    } catch (error) {
      $.ui.toast("Aegis: CRG 自动安装未完成：" + String(error?.message ?? error));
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
