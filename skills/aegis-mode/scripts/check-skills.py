#!/usr/bin/env python3
"""校验 aegis 技能树的结构一致性。用法: python3 skills/aegis-mode/scripts/check-skills.py [skills 目录]

把「路由器与叶子一一对应、引用可解析、Codex 策略与 frontmatter 一致」从文字约定变成可重跑的检查。
退出码 0 表示全部通过，1 表示存在违规。
"""
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]
ROUTER_DIR = ROOT / "aegis-mode"
ROUTER = ROUTER_DIR / "SKILL.md"
errors = []


def err(msg):
    errors.append(msg)


def read(p):
    return p.read_text(encoding="utf-8")


def frontmatter(text):
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    return m.group(1) if m else None


router_text = read(ROUTER)

# R1 每个技能：frontmatter 的 name 等于目录名；禁用模型自动调用的必须有 Codex 策略文件
for d in sorted(p for p in ROOT.iterdir() if p.is_dir()):
    skill = d / "SKILL.md"
    if not skill.is_file():
        continue
    fm = frontmatter(read(skill))
    if fm is None:
        err(f"R1 {d.name}: SKILL.md 缺少 frontmatter")
        continue
    m = re.search(r"^name:\s*(.+)$", fm, re.M)
    if not m or m.group(1).strip() != d.name:
        err(f"R1 {d.name}: frontmatter name 与目录名不一致")
    if re.search(r"^disable-model-invocation:\s*true\s*$", fm, re.M):
        y = d / "agents" / "openai.yaml"
        if not y.is_file() or "allow_implicit_invocation: false" not in read(y):
            err(f"R1 {d.name}: 已禁用模型自动调用，但缺少 agents/openai.yaml 或策略不是 false")

# R2 原则叶子与路由器「原则」索引一一对应。索引条目形如 `- **English Title（中文）。**`，
#    条目名转 kebab 后加 principle- 前缀应等于叶子目录；也可在条目行里显式写出 principle-<name>
principles_section = router_text.split("## 原则", 1)[-1].split("## 自主性", 1)[0]
entries = []
for line in principles_section.splitlines():
    m = re.match(r"- \*\*([A-Za-z][A-Za-z'’, -]*)", line)
    if m:
        title = m.group(1).strip()
        explicit = re.findall(r"principle-[a-z][a-z-]*[a-z]", line)
        # Some non-principle skills are intentionally linked from this section
        # (for example SVN Query). Only classify entries as principles when the
        # derived leaf exists or the line explicitly names a principle leaf.
        kebab = "principle-" + re.sub(r"[^a-z0-9-]", "", title.lower().replace(" ", "-"))
        linked_non_principle = re.findall(r"[（(]([a-z][a-z0-9-]+)[）)]", line)
        if not explicit and (
            "svn-query" in line
            or any((ROOT / name / "SKILL.md").is_file() and not name.startswith("principle-") for name in linked_non_principle)
        ):
            continue
        entries.append((title, kebab, explicit))
leaf_dirs = {d.name for d in ROOT.glob("principle-*") if (d / "SKILL.md").is_file()}
resolved = set()
for title, kebab, explicit in entries:
    hit = [n for n in [kebab] + explicit if n in leaf_dirs]
    if not hit:
        err(f"R2 索引条目「{title}」找不到对应的 principle-* 叶子")
    resolved.update(hit)
for name in sorted(leaf_dirs - resolved):
    err(f"R2 {name}: 路由器原则索引里没有对应条目")

# R3 所有技能与 playbook 里出现的 principle-<name> 引用都必须有目录
for f in list(ROOT.glob("*/SKILL.md")) + list(ROUTER_DIR.glob("playbooks/*.md")) + list(ROOT.glob("principle-*/SKILL.md")):
    for name in set(re.findall(r"principle-[a-z][a-z-]*[a-z]", read(f))):
        if not (ROOT / name).is_dir():
            err(f"R3 {f.relative_to(ROOT)}: 引用了不存在的 {name}")

# R4 相对路径链接可解析
for f in list(ROUTER_DIR.glob("playbooks/*.md")) + [ROUTER]:
    for rel in set(re.findall(r"`((?:\.\./)+[\w./-]+\.md)`", read(f))):
        if not (f.parent / rel).resolve().is_file():
            err(f"R4 {f.relative_to(ROOT)}: 链接 {rel} 不存在")

# R5 playbook 文件不得以 frontmatter 分隔线开头，且每个 playbook 都登记在路由器中
norm = lambda s: re.sub(r"[-\s]+", " ", s.lower())
router_norm = norm(router_text)
for f in sorted(ROUTER_DIR.glob("playbooks/*.md")):
    if read(f).lstrip().startswith("---"):
        err(f"R5 {f.name}: 以 --- 开头，playbook 不是带 frontmatter 的技能")
    if any(l.strip() == "---" for l in read(f).split("\n")):
        err(f"R5 {f.name}: 含单独的 --- 分隔线，其后的规则会游离在结构之外")
    if norm(f.stem) not in router_norm:
        err(f"R5 {f.name}: 路由器 Playbook 清单里没有登记")

# R6 路由器要求的子代理定义必须存在
agent = ROOT.parent / "agents" / "aegis-agent.md"
if "aegis-agent" in router_text and not agent.is_file():
    err("R6 路由器要求 subagent_type aegis-agent，但 agents/aegis-agent.md 不存在")

# R7 路由器里不得同时出现两份 Playbook 清单（单一事实来源）
if len(re.findall(r"Autopilot-stack", router_text)) > 1:
    err("R7 路由器里 Playbook 清单重复出现")

# R8 Claude Code 主路径里不得残留 Cursor 专属内容（映射表与重写说明除外）
import json
FORBIDDEN = [r"xhigh-fast", r"high-fast", r"generalPurpose", r"cursor-team-kit", r"gemini-4", r"\.cursor/rules", r"environment: \"cloud\"", r"AskQuestion"]
ALLOW = {
    ROUTER_DIR / "references" / "harness-other.md",
    ROOT / "setup-aegis" / "SKILL.md",
    ROOT / "aegis-help" / "SKILL.md",
}
for f in list(ROOT.glob("**/*.md")):
    if f in ALLOW or "node_modules" in f.parts:
        continue
    text = read(f)
    for pat in FORBIDDEN:
        if re.search(pat, text):
            err(f"R8 {f.relative_to(ROOT)}: 含 Cursor 专属内容 {pat}")

# R9 Claude Code 原生项目 Hooks：settings.json 注册有效，脚本路径可解析
FRAMEWORK_ROOT = ROOT.parent
settings_path = FRAMEWORK_ROOT / "settings.json"
try:
    settings = json.loads(read(settings_path))
    hooks = settings.get("hooks", {})

    def registered(event, filename, expected_if=None):
        for group in hooks.get(event, []):
            if event == "PreToolUse" and group.get("matcher") != "Bash|PowerShell":
                continue
            for handler in group.get("hooks", []):
                command = handler.get("command", "")
                condition = handler.get("if")
                if filename in command and (expected_if is None or condition == expected_if):
                    script = FRAMEWORK_ROOT / "hooks" / filename
                    if not script.is_file():
                        err(f"R9 {event}: 注册脚本不存在 {script.relative_to(FRAMEWORK_ROOT)}")
                    return True
        return False

    if not registered("UserPromptSubmit", "aegis-routing.py"):
        err("R9 settings.json 未通过 UserPromptSubmit 注册 aegis-routing.py")
    if not registered("PreToolUse", "block-direct-git-commit.py", "Bash(git *)"):
        err("R9 settings.json 未注册 Bash(git *) PreToolUse 提交拦截")
    if not registered("PreToolUse", "block-direct-git-commit.py", "PowerShell(git *)"):
        err("R9 settings.json 未注册 PowerShell(git *) PreToolUse 提交拦截")
    for group in hooks.get("PreToolUse", []):
        if group.get("matcher") == "Bash|PowerShell":
            for handler in group.get("hooks", []):
                if handler.get("if") in ("Bash(git *)", "PowerShell(git *)") and handler.get("onFailure") != "block":
                    err(f"R9 {handler.get('if')} 提交拦截必须设置 onFailure=block")
    deny_rules = settings.get("permissions", {}).get("deny", [])
    if "Bash(git commit*)" not in deny_rules:
        err("R9 settings.json 缺少 Bash(git commit*) 权限拒绝规则")
    if "PowerShell(git commit*)" not in deny_rules:
        err("R9 settings.json 缺少 PowerShell(git commit*) 权限拒绝规则")
    for rule in ("PowerShell(git push*)", "PowerShell(git reset --hard*)", "PowerShell(git clean -fd*)"):
        if rule not in deny_rules:
            err(f"R9 settings.json 缺少 {rule} 权限拒绝规则")
except Exception as e:
    err(f"R9 settings.json Hooks 配置不可用: {e}")

# R10 项目级模式不保留插件级 Hooks 注册入口
for legacy in (FRAMEWORK_ROOT / "hooks" / "hooks.json", FRAMEWORK_ROOT / "hooks" / "register.js"):
    if legacy.exists():
        err(f"R10 项目级模式不应包含插件级 Hooks 入口: {legacy.name}")

# R11 项目级模式不携带 Claude Code Plugin / Marketplace 元数据
plugin_metadata = FRAMEWORK_ROOT / ".claude-plugin"
if plugin_metadata.exists():
    err("R11 项目级 Aegis 不应包含 .claude-plugin 插件元数据目录")

if errors:
    print(f"发现 {len(errors)} 处违规：")
    for e in errors:
        print("  -", e)
    sys.exit(1)
print("全部通过")
