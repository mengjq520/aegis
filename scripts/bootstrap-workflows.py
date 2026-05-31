#!/usr/bin/env python3
"""Sync Slash Commands and Dynamic Workflow JS from workflows/ (YAML single source)."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WF_SRC = ROOT / "workflows"
CMD = ROOT / ".claude" / "commands"
WF_JS = ROOT / ".claude" / "workflows"

POLICY_REF = "CLAUDE.md policy block (aegis-platform-policy)"

# Slash command bodies: reference workflows/*.yml, do not duplicate policy text
COMMANDS: dict[str, str] = {
    "create-feature": f"""---
description: 建立新功能的标准流程（需求 → 实现 → 测试 → 审查）
argument-hint: [功能名称或任务简述]
---

按 `workflows/create-feature.yml` 执行；策略见 {POLICY_REF}。

1. 分析需求：围绕 $ARGUMENTS 阅读 SCHEMA.md、README.md、CLAUDE.md
2. 实现功能：最小改动；跑 `python3 scripts/test-workflows.py`
3. 测试：必须跑 test-workflows + 可选 `python3 scripts/run-eval.py`
4. 审查：按 `agents/code-reviewer.md` 输出 P0/P1/P2

Dynamic Workflow: `create-feature.js`
""",
    "validate-assets": f"""---
description: 校验 agents/skills/rules/hooks 是否符合 Aegis Schema v1
argument-hint: [agent|skill|rule|hook|all]
---

按 `workflows/validate-assets.yml` 执行；策略见 {POLICY_REF}。

1. **先跑** `bin/aegis validate` 或 `python3 scripts/test-workflows.py`（硬性门禁）
2. 再按 SCHEMA 分析 $ARGUMENTS（默认 all）资产 frontmatter
3. 输出通过/失败/警告报告

Dynamic Workflow: `validate-assets.js`
""",
    "fetch-tasks": """---
description: 从 dev-hub 拉取待办并整理计划
argument-hint: [可选关注点]
---

按 `workflows/fetch-tasks.yml` 执行；**必须**用 dev-hub MCP + dev-morning-task-fetch skill。
""",
    "decompose-task": """---
description: 分解 dev-hub 任务单/需求单
argument-hint: [RW-xxxxx 或 XQ-xxxxx]
---

按 `workflows/decompose-task.yml` 执行；**必须**用 devhub-task-decomposer skill + MCP。
""",
    "code-review": """---
description: 代码质量与安全审查
argument-hint: [审查目标，默认 git diff]
---

按 `workflows/code-review.yml` 与 `agents/code-reviewer.md` 审查 $ARGUMENTS。
可触发 `aegis-code-review.js`。
""",
    "architecture-review": """---
description: 架构合理性审查
argument-hint: [审查范围]
---

按 `workflows/architecture-review.yml` 与 `agents/architecture-reviewer.md` 执行。
""",
    "submit-task": """---
description: 向 dev-hub 提交任务单更新
argument-hint: [RW-xxxxx]
---

按 `workflows/submit-task.yml` 执行；**必须**用 update-task-info skill + MCP。
""",
    "add-agent": """---
description: 新增符合 Schema 的 Agent
argument-hint: [agent-name] [purpose]
---

按 `workflows/add-agent.yml` 执行；完成后 `python3 scripts/test-workflows.py`。
""",
    "add-skill": """---
description: 新增符合 Schema 的 Skill
argument-hint: [skill-name] [触发短语，逗号分隔]
---

按 `workflows/add-skill.yml` 执行；完成后 `python3 scripts/test-workflows.py`。
""",
    "git-commit": """---
description: 按项目规范安全提交代码
argument-hint: [commit 意图简述]
---

按 `workflows/git-commit.yml` 与 CLAUDE.md policy：仅用户明确要求时 commit。
""",
    "sync-hooks": """---
description: 校验 hooks 与 settings.json 一致性
---

按 `workflows/sync-hooks.yml` 执行；运行 `python3 scripts/test-workflows.py --hooks-only`。

Dynamic Workflow: `sync-hooks.js`
""",
}

CREATE_FEATURE_JS = """\
export const meta = {
  name: 'create-feature',
  description: '建立新功能（分析 → 实现 → 测试 → 审查）',
  whenToUse: '实现平台功能或资产变更',
  phases: [
    { title: '分析', detail: '需求与约束' },
    { title: '实现', detail: '最小改动' },
    { title: '测试', detail: 'test-workflows + eval' },
    { title: '审查', detail: 'code-reviewer' },
  ],
}

const featureName =
  typeof args === 'string' ? args : (args && args.feature_name) || '未命名功能'

phase('分析')
const analysis = await agent(
  '围绕「' + featureName + '」分析需求；遵循 CLAUDE.md policy。输出 JSON { goals, constraints, acceptance }',
  {
    label: 'feature:analyze',
    phase: '分析',
    schema: {
      type: 'object',
      properties: {
        goals: { type: 'array', items: { type: 'string' } },
        constraints: { type: 'array', items: { type: 'string' } },
        acceptance: { type: 'array', items: { type: 'string' } },
      },
      required: ['goals', 'constraints', 'acceptance'],
    },
  },
)

phase('实现')
const impl = await agent(
  '最小改动实现「' + featureName + '」。约束：' + JSON.stringify(analysis),
  { label: 'feature:implement', phase: '实现' },
)

phase('测试')
const testResult = await agent(
  '在项目根运行 python3 scripts/test-workflows.py 与 python3 scripts/run-eval.py，汇报结果。实现摘要：' + impl,
  { label: 'feature:test', phase: '测试' },
)

phase('审查')
const review = await agent(
  '按 agents/code-reviewer.md 审查改动，输出 P0/P1/P2。测试：' + testResult,
  { label: 'feature:review', phase: '审查', agentType: 'code-reviewer' },
)

return { featureName, analysis, review }
"""

VALIDATE_ASSETS_JS = """\
export const meta = {
  name: 'validate-assets',
  description: 'Schema 校验（脚本门禁 + 报告）',
  whenToUse: '验证平台资产合规',
  phases: [
    { title: 'Gate', detail: '运行 test-workflows.py' },
    { title: 'Scan', detail: 'SCHEMA 扫描' },
    { title: 'Report', detail: '中文报告' },
  ],
}

phase('Gate')
const gate = await agent(
  '在项目根执行 python3 scripts/test-workflows.py，原样汇报退出码与终端输出要点。',
  { label: 'validate:gate', phase: 'Gate' },
)

phase('Scan')
const scan = await agent(
  '阅读 SCHEMA.md。扫描 agents/ 与 skills/ frontmatter，返回 JSON { errors, warnings, passed }。门禁结果：' + gate,
  {
    label: 'schema-scan',
    phase: 'Scan',
    schema: {
      type: 'object',
      properties: {
        errors: { type: 'array', items: { type: 'object' } },
        warnings: { type: 'array', items: { type: 'object' } },
        passed: { type: 'number' },
      },
      required: ['errors', 'warnings', 'passed'],
    },
  },
)

phase('Report')
const report = await agent(
  '根据门禁与扫描写中文校验报告：' + JSON.stringify(scan),
  { label: 'schema-report', phase: 'Report' },
)

return report
"""

SYNC_HOOKS_JS = """\
export const meta = {
  name: 'sync-hooks',
  description: '校验 hooks 与 settings.json',
  whenToUse: '修改 hooks 或 settings.json 后',
  phases: [
    { title: 'Check', detail: 'test-workflows --hooks-only' },
    { title: 'Report', detail: '修复建议' },
  ],
}

phase('Check')
const check = await agent(
  '执行 python3 scripts/test-workflows.py --hooks-only，返回 JSON { passed, errors, warnings }',
  {
    label: 'hooks:check',
    phase: 'Check',
    schema: {
      type: 'object',
      properties: {
        passed: { type: 'boolean' },
        errors: { type: 'array', items: { type: 'string' } },
        warnings: { type: 'array', items: { type: 'string' } },
      },
      required: ['passed', 'errors', 'warnings'],
    },
  },
)

phase('Report')
return await agent(
  '根据 hooks 校验写中文报告：' + JSON.stringify(check),
  { label: 'hooks:report', phase: 'Report' },
)
"""


def write_all() -> None:
    WF_SRC.mkdir(parents=True, exist_ok=True)
    CMD.mkdir(parents=True, exist_ok=True)
    WF_JS.mkdir(parents=True, exist_ok=True)

    yml_count = len(list(WF_SRC.glob("*.yml")))
    for name, content in COMMANDS.items():
        yml = WF_SRC / f"{name}.yml"
        if not yml.exists():
            print(f"  warn: missing {yml}")
        (CMD / f"{name}.md").write_text(content, encoding="utf-8", newline="\n")

    (WF_JS / "create-feature.js").write_text(CREATE_FEATURE_JS, encoding="utf-8", newline="\n")
    (WF_JS / "validate-assets.js").write_text(VALIDATE_ASSETS_JS, encoding="utf-8", newline="\n")
    (WF_JS / "sync-hooks.js").write_text(SYNC_HOOKS_JS, encoding="utf-8", newline="\n")

    print(f"YAML source: workflows/ ({yml_count} files, not overwritten)")
    print(f"Synced {len(COMMANDS)} Slash Commands")
    print("Wrote create-feature.js, validate-assets.js, sync-hooks.js")


if __name__ == "__main__":
    write_all()
