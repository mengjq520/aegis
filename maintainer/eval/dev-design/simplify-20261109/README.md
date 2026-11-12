# dev-design 精简候选

状态：PendingEvaluation；尚未启用。现有 skills/dev-design 与公开入口未修改。

## 已完成

- candidate/：移除平台职责，任务编号可选；单一路由、四部分共用模板，保留专业设计指南与路径检查。
- integration/：外层 Workflow 候选与迁出的前置脚本，保留原脚本逻辑。
- baseline/、proposal.diff、*-sha256.json：本次原始状态、候选差异与版本身份。
- validation.json：静态检查与评测阻断。

## 整合时需同步

1. 将 integration/preflight_design_task.py 放入 workflows/scripts/，只在 dev-workitem 尚未提供校验与启动证据时使用。
2. 将 Workflow 候选与 commands/design-task.md 的入口说明同步：先由 dev-workitem 管平台，三类软件设计调用 dev-design。
3. dev-workitem 的 task-modes.md、design-proposal.md：保留需求设计分支；架构/概要/详细设计路由到 dev-design，不再强制另一份模板。此项涉及第二个 Skill，按 add-capability 的一次一个 target 另做提案。
4. baseline 中 standard.md 没有入口引用；候选移除该模板，避免默认“评审已通过”。架构模板合并到共用模板。
5. 真实任务评测通过后，经既有采纳事务启用；当前不得直接复制候选到 skills/。

## 评测阻断

按 workflows/skill-evolve.yml，pick-target 当前选择 git-commit；dev-design 缺少合格任务集、匹配的持久 Wiki pattern 与 offline runner/score/dataset。没有改跑其他 target 或伪造任务评测。

仓库 validate 当前有 87 errors、1 warning；候选尚未加载，不能以此判定候选行为效果。
