# Skill Impact Ledger

| date | proposal | target | outcome | reason | diff_summary |
| ---- | -------- | ------ | ------- | ------ | ------------ |
| 2026-09-10 | 精简 dev-backfill「4 次分推」为一次调用 | skills/dev-backfill/SKILL.md | Accepted | not_applicable（文档修正，非行为演化）。实测：一次 update_task_info + append_update=false 传齐 edit_description/modified_file/suggestion/self_test_desc，get_task_info 读回四字段全部完整、`<br/>` 无损。SKILL.md 已落地 3 处修改，aegis_harness.py validate 通过（0 error 0 warning） | Step4 删「4 次分推」示例；注意事项删「禁止同批」；能力边界补实测结论 |
| 2026-10-19 | 设计类型固定详细设计103；设计方案富文本渲染+回读校验 | skills/dev-workitem/references/task-creation.md | Accepted | 用户明确要求，修复 202607240680 建单暴露的两个流程缺口 | §3.1 拆分粒度改为「1 详细设计+1 开发」、设计类型固定 type=103；新增 §5 design_description HTML 格式与 get_task_info 回读校验 |
| 2026-10-19 | 补齐 sync-requirement-versions 契约字段并登记清单 | skills/sync-requirement-versions/SKILL.md, skills/install-manifest.json | Accepted | 修复 aegis-skill-gate 既有 FAIL（6 项契约缺失） | 增加 responsibility/risk/tier/inputs/outputs/boundaries/failure_codes/gates；optional 清单登记 |
| 2026-11-11 | 设计方案范围钉死 + 设计/开发分处理人 | skills/dev-workitem/references/design-proposal.md, skills/dev-workitem/references/task-creation.md | Accepted | 202611060215 方案被连否三次的根因是范围未在 G4 一次写死；设计单与开发单处理人不同（赵晟 / 王欢欢）无口径 | design-proposal.md §3 增两条禁止（三组范围条目未确认即出方案、擅自放宽客户约束）；task-creation.md §3.3 增设计/开发分处理人解析规则（get_project_member roleCodeList=["1"]，按单所属项目解析）；aegis-skill-gate PASS |
| 2026-11-11 | 设计方案回填后同步启动设计单并填报设计单工时 | skills/dev-workitem/references/task-creation.md | Accepted | 用户明确要求：设计单启动与工时填报并入同一轮，避免留到交付收口才补 | §7 步骤3 改为「启动设计任务并同步填报设计单工时」、要点同步；§7.2 增设计单工时填报时机与取值（按 delivery.yml workload 默认）；aegis-skill-gate PASS |
