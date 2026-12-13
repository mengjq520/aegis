#!/usr/bin/env python3
"""校验 aegis 技能树的结构一致性。用法: python3 skills/aegis-mode/scripts/check-skills.py [skills 目录]

把「路由器与叶子一一对应、引用可解析、Codex 策略与 frontmatter 一致」从文字约定变成可重跑的检查。
退出码 0 表示全部通过，1 表示存在违规。
"""
import json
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

# Aegis 内部能力由路由按路径读取，避免自动触发或单独注册命令。
overrides = json.loads(read(ROOT.parent / "settings.json")).get("skillOverrides", {})
if overrides.get("aegis-mode", "on") != "on":
    err("R1 aegis-mode 必须保持可调用")

# R1 每个技能：frontmatter 的 name 等于目录名；禁用模型自动调用的必须有 Codex 策略文件
for d in sorted(p for p in ROOT.iterdir() if p.is_dir()):
    skill = d / "SKILL.md"
    if not skill.is_file():
        continue
    if d != ROUTER_DIR and overrides.get(d.name) != "off":
        err(f"R1 {d.name}: 内部技能需要在项目 skillOverrides 中关闭独立调用")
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

# R2 统一路由和按需加载的领域索引分别对照清单，两组原则互斥。
manifest = json.loads(read(ROOT.parent / "aegis-alignment.json"))
indexes = {"upstream": ROUTER, "devhub": ROUTER_DIR / "references/context.md"}
claimed = set()
for layer, source in indexes.items():
    index = read(source).split("## 原则", 1)[1].split("\n## ", 1)[0]
    entries = []
    for line in index.splitlines():
        title = re.match(r"- \*\*([A-Za-z][A-Za-z'’, -]*)", line)
        if title:
            explicit = re.search(r"principle-([a-z][a-z-]*[a-z])", line)
            entries.append(explicit[1] if explicit else re.sub(
                r"[^a-z0-9-]", "", title[1].strip().lower().replace(" ", "-")))
    if sorted(entries) != sorted(manifest[layer]["principles"]) or claimed.intersection(entries):
        err(f"R2 {layer} 原则与清单不符或跨层重复 {entries}")
    claimed.update(entries)
actual = {d.name[len("principle-"):] for d in ROOT.glob("principle-*") if (d / "SKILL.md").is_file()}
if actual != claimed:
    err(f"R2 原则目录差异 {actual ^ claimed}")

# R3 所有技能与 playbook 里出现的 principle-<name> 引用都必须有目录
for f in list(ROOT.glob("*/SKILL.md")) + list(ROOT.glob("*/playbooks/**/*.md")) + list(ROOT.glob("*/references/*.md")):
    for name in set(re.findall(r"principle-[a-z][a-z-]*[a-z]", read(f))):
        if not (ROOT / name).is_dir():
            err(f"R3 {f.relative_to(ROOT)}: 引用了不存在的 {name}")

# R4 相对路径链接可解析
for f in list(ROOT.glob("*/playbooks/**/*.md")) + list(ROOT.glob("*/SKILL.md")):
    for rel in set(re.findall(r"`((?:\.\./)+[\w./-]+\.md)`", read(f))):
        if not (f.parent / rel).resolve().is_file():
            err(f"R4 {f.relative_to(ROOT)}: 链接 {rel} 不存在")

# R5 playbook 文件不得以 frontmatter 分隔线开头，且每个 playbook 都登记在路由器中
norm = lambda s: re.sub(r"[-\s]+", " ", s.lower())
for f in sorted(ROOT.glob("*/playbooks/**/*.md")):
    router_norm = norm(read(ROOT / f.relative_to(ROOT).parts[0] / "SKILL.md"))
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

# R8 Claude Code 主路径不得残留 Cursor 专属内容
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

    if not registered("SessionStart", "route.py"):
        err("R9 settings.json 未通过 SessionStart 注册 route.py")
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
