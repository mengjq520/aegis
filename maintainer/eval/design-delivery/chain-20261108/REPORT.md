# 三项设计 Skill 串接调整

状态：**候选内容已完成；结构检查通过；PendingEvaluation，尚未启用。**

## 调整结果

1. dev-design 3.3.0 候选：保留单份设计文件，以结构化 handoff 传递真实任务、需求、路径、自检和验收证据；不把 ready_for_review 当成批准。
2. design-delivery 1.1.0 候选：默认单任务、平台回填；需求汇总与 Word 正式附件为明确选择。逐任务映射，不要求三种成果齐全。经规定 backfill 路径回填，不直调工具绕过。
3. task-completion 1.5.0 候选：统一拒绝即停止；区分已入账、明确未入账及未知；工时未知不补记。父任务完成前收齐后续配置，恢复跳过已成功操作。后续开发任务明确选 development 或 none，不推定架构和概要设计都必须建立开发任务。
4. 交付检查器只核验交付；任务完成检查器负责父任务、工时和本次必需开发任务。不要求自动启动后续任务。
5. 既有 design-task 入口提供替换候选，未新建 Slash；platform bridge 的传输层 SUCCESS 不得掩盖业务 BLOCKED/PARTIAL。
6. 交接 schema、安装清单最小新增提案、逐目标 baseline/candidate/diff/SHA-256、可重复结构验证脚本均已保存。

## 候选位置

- ../dev-design 对应实际目录：`maintainer/eval/dev-design/chain-20261108/candidate/`
- 当前交付 Skill：`maintainer/eval/design-delivery/chain-20261108/candidate/`
- 完成 Skill：`maintainer/eval/task-completion/chain-20261108/candidate/`
- 串接 Workflow、schema、交付检查器及安装清单提案：本目录 `integration/`

各目标单独准备，尚未合并或采用。正常 skills、workflows 及安装清单没有本次写入。原工作区既有修改保留。

## 验证

运行：`python3 maintainer/eval/design-delivery/chain-20261108/validate_candidates.py`

- 三个候选的 Aegis Skill 契约：0 error、0 warning。
- YAML、Markdown 相对引用：通过。
- handoff schema：2 个有效输入通过，8 个无效输入拒绝。仅证明资料结构约束，不证明验收真实性。
- 三个正常 Skill 目录与本次提案前完整快照 SHA-256 一致。
- 整仓 `aegis_harness.py validate`：92 errors、1 warning，失败日志见 repository-harness.log。候选不在正常扫描路径，错误来自当前工作区的缺失资产、未登记 Skill 和不完整契约。
- 未执行真实平台请求、Word 渲染、任务完成或工时写入；没有真实任务效果改善结论。

## 启用阻断与后续

1. AEGIS.md §6 及 workflows/skill-evolve.yml 要求真实任务配对评测；本次 pick-target 返回 git-commit，counts 只有 git-commit=8、dev-workitem=8、decompose-story=3、wiki-maintain=2。这三个目标未进入合格任务计数，不能改跑不相关夹具或宣称 Accepted。后续依既有闭环逐目标评测，不手工制造采纳证据。
2. rules/common/api.md 要求 dev-workitem/backfill，但工作区该 Skill 当前缺失。需原工作项改造提供有效适配器，并核实其能表达设计方案字段覆盖写入；本提案不恢复用户正在调整的资产，也不改写平台规则绕过。
3. 严格匹配配置与工时入账查询尚无已验证的工具绑定，不能保证自动完成。候选会在缺少能力时停止，不以任务详情无工时行推定未入账。
4. 工时及完成脚本沿用本次基线；其平台返回、日期和查重语义需实测。候选指令不能替代平台幂等机制或硬闸门。
5. 评测与依赖齐备后，依 aegis-capability-adopt.py 的 prepare/check/adopt 事务处理，绑定最终候选 SHA-256 与有效采用记录。安装清单和 Workflow 从最新版本做最小合并，不直接覆盖其他并发修改。

本次用户已授权完成修订工作，无需重新确认一般编辑。尚未启用的原因是现行项目评测规范与缺少必要适配能力，并非等待重复授权。
