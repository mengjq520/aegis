# Skill Impact Ledger

| date | proposal | target | outcome | reason | diff_summary |
| ---- | -------- | ------ | ------- | ------ | ------------ |
| 2026-10-19 | 设计类型固定详细设计103；设计方案富文本渲染+回读校验 | skills/decompose-story/references/task-creation.md | Accepted | 用户明确要求，修复 202607240680 建单暴露的两个流程缺口 | §3.1 拆分粒度改为「1 详细设计+1 开发」、设计类型固定 type=103；新增 §5 design_description HTML 格式与 get_task_info 回读校验 |
| 2026-10-19 | 补齐 sync-requirement-versions 契约字段并登记清单 | skills/sync-requirement-versions/SKILL.md, skills/install-manifest.json | Accepted | 修复 aegis-skill-gate 既有 FAIL（6 项契约缺失） | 增加 responsibility/risk/tier/inputs/outputs/boundaries/failure_codes/gates；optional 清单登记 |
