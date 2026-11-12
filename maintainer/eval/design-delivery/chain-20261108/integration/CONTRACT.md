# 设计链交接契约（候选）

状态：PendingEvaluation，未接入正常发现或执行路径。

`design-task.yml` 是既有入口的替换候选，不另建 Slash。三项 Skill 依序独立提案、独立评测，依赖齐备后才可启用整个串接。

## 设计到交付

`design_result.handoff` 对应 `handoff.schema.json`。自检使用 `self_check: {status, open_issues}`；acceptance 没有时为 null，有时包含 accepted、实际证据路径及其绑定的成果修订或内容指纹。schema 只检查结构，不证明文件、验收或平台事实。交付节点必须读取实际来源。

## 交付到完成

只接受当前任务的 DELIVERED 与真实回读。任务编号、需求、产品、设计类型必须一致。工时、人员及后续任务配置来自用户或可靠平台来源，不能从设计工时预估代填。完整来源与操作记录保留在原交付目录／Run Record，不建立第二套任务状态机。

交付整体 DELIVERED 后才进入完成节点；汇总有部分失败则先修复交付，不偷偷完成其中几笔。后续逐任务完成有部分成功时，保留各自完成、工时与子任务证据，再从失败步骤恢复。

## 采用前依赖

- 正常加载路径中的 dev-workitem/backfill 当前缺失；其恢复由原工作项调整负责，本提案不覆盖。
- backfill 必须确认能表达本次实际设计字段及覆盖写入；不匹配时阻断。
- 严格匹配配置与工时入账查询尚无已验证的工具绑定；能力未知时安全停止。
- 完成脚本仍执行既有类型与主题判断；任务标题和需求标题不同不可混用。实际平台行为须联调，不能只凭离线文件判定可用。
- 交付检查器采用候选 integration/design-delivery-checker.md；完成检查器采用 task-completion 候选包内 checks 文件。
- install-manifest.json 只展示新增 design-delivery 的预期差异；采用时从当时最新清单做最小合并，不覆盖其他并发变更。
- 候选均为行为变更，真实配对评测与采用事务未完成前，不复制到 skills/ 或 workflows/。不以本次结构检查冒充 Accepted。
