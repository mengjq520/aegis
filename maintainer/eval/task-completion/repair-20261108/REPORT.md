# task-completion 修复报告

日期：2026-11-08。状态：**PendingEvaluation / 平台验收受阻**。候选本机修复与离线验证已完成，尚未采纳或替换正式 Skill，未操作任何平台任务。

## 问题与修复

| 问题 | 候选处理 |
| --- | --- |
| 标题与方案标点清理不一致，正常方案被误挡 | Unicode、大小写、标点正规化一致；文字匹配只作为线索 |
| 空主题、短主题无条件放行 | 空主题拒绝；短主题要求匹配；不再剔除业务主题中的“开发” |
| 语义相符但文字未命中无恢复路径 | 接受绑定当前任务快照的真实主题核验证据；不得自动生成结论 |
| 字符串任务类型码误挡、冲突码名误放 | 接受数字字符串；类型码与名称矛盾时拒绝 |
| 直接取查询首行、缺失编号默认通过 | 按任务编号精确选唯一结果；缺失、重复、业务错误均拒绝 |
| NaN、产品错配、历史日期、空工时描述 | 有限数值、产品一致性、当日日期和必填描述检查 |
| 完成接口可重复提交、超时后结果不明 | 请求前持久化回执、同任务锁、成功复用；非成功及超时保留 pending |
| 未知请求永久卡死或盲目重试 | 使用任务快照及独立 attempt_id 绑定恢复证据，仅本地解析 completed/not_applied，保留历史 |
| 已完成任务或主题未命中无法取得核验快照 | --inspect 只读取证，不要求工时、日期或方案先通过 |
| 检查器仍要求旧审批、哈希、特定工时脚本 | 与主 Skill 同步，接受完成接口的工时写入证据，不强制重复填报 |
| 任务详情缺工时明细时自动补记 | 已入账、明确未入账、未知三态；未知不补记 |
| 严格匹配只有永久停止规则 | 独立能力分支，保留平台回应；无正式支持路径时报 PLATFORM_ACTION_REQUIRED，允许证据核验后恢复 |

严格匹配的真实完成适配器仍未实现：缺少可访问的正式平台契约及真实失败案例。没有猜测“先建开发任务即可完成”，没有更改平台开关。新增核验证据 JSON 是候选本地输入，不是新造的平台字段。平台状态字段尚未联调，因此当前候选正式提交需要绑定快照的状态核验证据；这是发布前仍需收敛的适配限制。

## 变更档案

candidate/ 为完整隔离候选，baseline/ 为任务开始时的原始快照。仅 6 个 Skill 档案有差异：

- SKILL.md
- scripts/finish_task.py
- checks/task-completion-checker.md
- references/platform-completion-adapter-contract.md
- references/mcp-workload.md
- examples/task-completion-input.example.json

proposal.diff 为可审阅补丁；baseline-sha256.json 与 candidate-sha256.json 固定内容身份。正式 skills/task-completion/ 的原始档案哈希已逐项比对，未改变。

## 验证证据

- 12 项旧版可运行的缺陷回归：1 通过、10 失败、1 错误；候选 12 项通过。见 baseline-regression.log、candidate-regression.log。
- 候选完整回归：34 项通过。见 candidate-full-regression.log。
- 候选独立 Aegis Skill 契约检查：0 错误、0 警告。见 structure-check.json。
- Python AST、JSON、Markdown 相对连结及档案尾端空白检查通过。
- git diff --check 通过；新档案另做空白检查。
- 独立只读审查提出的未知结果重试、回执恢复、主题取证循环及状态矛盾问题均已处理并覆盖测试。最后限定复核通过；未执行独立真实平台测试。
- 仓库完整 harness：74 错误、1 警告，主要来自既有 dev-workitem/security-review 缺失、其他新增 Skill 的契约与清单缺失。见 repository-harness.log。本次未修改这些档案，未把全仓检查报告为通过。

复现命令：

```bash
python3 -B maintainer/eval/task-completion/repair-20261108/test_finish_task.py
```

这些为脚本级缺陷回归，不是旧版/候选版真实 Agent 任务配对评测，不能据此标 Accepted 或宣称业务收益。

## 外部阻断与未完成验收

1. 授权 dev-hub 查询在读取凭证时失败：missing environment variable: HUNDSUN_DEVOPS_ACCESS_KEY。未发送平台请求。
2. 本机 dev-cli 0.0.105 存在；--version 显示 desktop-client: not running。
3. dev-cli mcp finish_task -h --json 的首次受限执行网络失败；按权限流程重试后得到正式错误：请求超时（30s），desktop-client 无响应；要求检查客户端及后端 WebSocket。
4. 正式 skill-evolve.yml 要求真实配对评测、候选哈希及采纳事务。pick-target 当前选择 git-commit，task-completion 没有完成态样本，不得改跑其他 Skill 夹具冒充评测。因此保留 PendingEvaluation，未触碰正常发现路径。
5. 本次用户没有提供具体设计任务编号、实际工时及开发任务配置；排错与修复授权不能当作任意平台任务的写入授权。

后续须先恢复 desktop-client 的正常平台连线，或在执行环境提供既有授权凭证（不要贴进聊天或仓库），随后查询正式完成/状态/严格匹配契约，使用获授权真实案例完成适配及验收，再按项目流程评测与采纳候选。未满足前不能宣称真实设计任务已能完成。
