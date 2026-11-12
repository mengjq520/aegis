# dev-design 重整提案

状态：PendingEvaluation。此目录为维护者候选，不进入 Skill 安装清单或正常发现路径。

## 目标与依据

依用户要求，参考 `skills/dev-workitem-new/SKILL.md` 的短入口、意图路由、模式独立和按需加载结构；不复制其平台业务规则、角色设定或已有相互矛盾的写入规定。

问题类别保持为“将需求与工程约束转换为可实施、可追溯的软件设计成果”。保留一个入口和四种模式，delivery 仅整理本地成果，不成为平台事务编排器。

## 包结构

- `candidate/dev-design/SKILL.md`：输入输出、模式路由、按需加载、共同执行与返回。
- `candidate/dev-design/references/{architecture,overview,detailed,delivery}.md`：各模式独有的方法与检查。
- `candidate/dev-design/template/design.md`：共用主文档模板。
- `baseline/dev-design/`：提案前完整文件副本，包含用户未跟踪内容。
- `baseline-sha256.json`：提案前文件摘要。
- `proposal.diff`：完整新旧差异，不依赖目标文件是否受 Git 跟踪。
- `validation.json`：本轮结构检查与证据边界。
- `repository-validation.txt`：全仓验证原始输出。

## 与参考模式的对应

| dev-workitem-new 的模式 | dev-design 的采用方式 |
| --- | --- |
| 一个问题类、多个操作模式 | 一个软件设计能力、四种设计/整理模式 |
| 显式 mode 与明确意图路由 | 合法 mode 优先；清楚意图可推定，冲突或歧义才询问 |
| 首次只读一份模式文件 | 只读当前 reference，产出时再载入模板 |
| 已有 task_detail 不重复查询 | 复用 context 中已取得事实，仅补证据缺口 |
| 独立调用各模式 | 不强制先走平台、架构、概要，再做局部详细设计 |
| 写入边界集中声明 | 本地设计生成；平台状态/回填由外层处理 |

## 明确的行为变化

1. 名称统一为 `dev-design`，候选版本为 3.0.0；原 `design` 调用方需要在正式采用时迁移。
2. mode 不再要求用户手动填写；明确意图可以路由，多模式无明确顺序时询问。
3. requirement/task/product 编号不再是所有调用的前置条件；只有编号不能生成设计，须先由工作项能力提供事实。
4. 不要求所有设计拆成大量文件；默认一份有完整正文的主文档，附录按需。
5. 不创建自己的审批状态机、操作账本或第二套运行记录；`ready_for_review` 只是本次自检结果。
6. delivery 不回填、不上传、不恢复外部写入；旧 EXECUTE/RESUME 明确阻断，REGISTER_AND_PREPARE 只兼容本地整理。
7. 成果不强制包含全部三种设计；以用户交付范围为准，缺少必要部分仍报告缺口。
8. 保留金额精度、数据库方言、事务代理、锁失效与消息幂等等具体设计检查。

## 验收与当前证据

- AC-1：入口名称与目录相同，含 Aegis 必要栏位与唯一 responsibility。结构检查通过。
- AC-2：四模式路由、首次文件、停止边界明确；包内九个相对链接均可解析。静态检查通过，尚无模型行为证据。
- AC-3：无角色扮演、旧 Skill 调用名、失效 README 引用或 WF-08 编排；共用模板可读。静态检查通过。
- AC-4：reference 保留具体设计方法，能记录事实、假设、需求追溯与验证方式。正文人工审阅完成，任务效果待评测。
- AC-5：原 `skills/dev-design/` 与快照逐文件摘要相同；未修改清单、Workflow 或平台映射。快照检查通过。

原包 1,444 行；候选运行包 217 行，入口从 209 行减为 99 行。行数仅表示文字体积，不代表 Token、时延或任务质量提升；同时包含功能边界缩减，不构成等价压缩收益。

全仓 `python3 skills/scripts/aegis_harness.py validate --json` 返回 588 errors、3 warnings；输出涉及现有多项未登记/缺契约资产和旧 dev-design 名称不符。候选位于 maintainer 下，不参与正常发现。该结果不是候选通过全仓 CI，详见原始输出。

## 评测与采用边界

按 `workflows/add-capability.yml` / `workflows/skill-evolve.yml` 查证：pick-target 返回 git-commit（ready=true），计数中没有 dev-design；持久 Wiki 无 dev-design 对应 pattern，且没有本能力 offline runner/score/dataset。本轮不改跑其他 Skill 的评测，不创建伪造真实案例。

因此状态为 PendingEvaluation，未跑任务级配对评测，未宣称 Accepted 或收益，未安装或发布候选。后续须取得真实使用案例并按现有演化流程评测；满足条件后绑定候选摘要，再经采用事务处理。

没有修改公开架构、建置或部署事实，不更新专案根指令。本轮为候选设计且没有完成态任务轨迹，略过 Wiki 编译，避免把静态审阅写成实测成功经验。
