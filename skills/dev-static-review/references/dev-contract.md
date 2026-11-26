# DEV 节点共同契约 V1.3（core3）

## 事实与路径
- 从当前节点配置、任务正文、关联需求、已审核设计成果及授权工作区解析任务身份。设计属于概要、详细或架构中的当前任务类型，不要求三个并行存在。不固定依赖 DES-04。
- task_no、product_no、work_space 必须可验证；modify_version 未注入时，优先通过已授权平台只读能力读取真实版本，记录来源，无法核实时待确认。不得把未替换变量作为路径创建目录。
- 平台工具名称和参数必须从本次运行实际可用工具文档确认；不得虚构 MCP/API。平台不可用时说明事实来源限制，不凭需求标题补造正文或审批。
- 仓库与工作区分别解析并规范化。仓库可位于工作区子目录；所有写入必须在授权范围，解析符号链接后仍须符合范围。
- 产物位于工作区 dev/<task_no>/<DEV-xx>/。任务号须为安全单路径段；若项目已有明确目录约定，先协调节点配置，不静默改目录。
- 当前报告覆盖更新前将旧版放入该节点 history/<run_id>/；同一执行重试复用 run_id。实际执行标识不可得时生成唯一标识并记录其生成来源。

## 证据与一致性
- 每份产物写 task_no、node_code、run_id、modify_version、生成时间、仓库真实路径、branch、base_head、current_head、范围和状态。命令证据写工作目录、完整脱敏命令、工具版本、开始/结束时间、退出码及日志真实路径。
- 除 HEAD 外，记录已跟踪差异（暂存与未暂存）和本任务未跟踪文件的内容指纹；仅 HEAD 相同不能证明代码未变。复用项目现有摘要工具，或用文件内容 SHA-256 清单；不能仅哈希文件名。
- 上游报告须匹配任务、版本、仓库和当前有效代码指纹。报告内“完成”不代表平台放行。旧结果、缺失日志、未运行检查不得算通过。
- 初始已有改动先记录归属；未能确认归属的文件不覆盖、不提交。不得自动 stash、reset、clean、checkout 覆盖、更改远程、跳过钩子或强推。
- 依赖变更、文件删除、数据库写入按任务与现有授权判定；超范围时停止对应动作并列出需要确认的具体影响。不得修改生产配置、执行生产 SQL、输出客户敏感数据或密钥。

## core3 设计说明

合并质量门禁（DEV-04 单节点串行多 Skill）为**有意设计**，用于减少 Agent 切换与重复 Preflight；评审时不得将其记为「单点负荷」缺陷。详见 `.claude/workflows/core3-design.md`。

## core3 门禁分工（tpl-1793931909149，优先于 legacy 人工段落）

| 节点 | AI 准入 | 人工 |
| --- | --- | --- |
| DEV-02 | `dev-plan-review` PASS | 无 |
| DEV-04 | `dev-code-review-checker` PASS（含 test/static review） | 无 |
| DEV-05 | `dev-merge-preflight-review` PASS | 无 |
| DEV-06 execute | 预检 PASS + `git-commit` 流水线 | 无 |
| DEV-06 check | `dev-commit-review` PASS | 无 |

core3 下：**不得以「缺少 DEV-05 人工批准」阻断 commit**；commit 以 DEV-05 AI 复核 + 指纹/清单一致为准。**全流程无人工闸**；`git push` 不在本模板内执行，由开发者在流程外自行操作。

## 状态与失败
- 节点状态：COMPLETED（本职责已完成）、NEEDS_CONFIRMATION（缺决策）、BLOCKED（硬性前提/验证不满足）。独立检查：PASS、FAIL、BLOCKED，不能以没有发现问题代替证据充分。
- 计划生成 COMPLETED 不等于计划获批；core3 下 DEV-02 以 `dev-plan-review` PASS 为准。DEV-05 AI PASS 允许进入 DEV-06 提交，**不等同** push 授权。
- 失败记录 issue_id、来源、复现、证据、严重性、影响、责任节点、重验要求。业务/代码缺陷建议回 DEV-03，设计/范围变化回 DEV-02，环境问题先恢复环境；不得在检查节点偷偷修业务代码。
- 修复后按新指纹重跑 DEV-04（合并质量门禁），必要时重跑 DEV-05；重跑次数遵循引擎配置，无配置最多建议三轮后转人工，禁止无限自修复。
- 仅输出 requested_next_node 建议，不调用未经确认的引擎状态接口，不声称已配置自动回流。平台只支持重试时说明实际支持范围。

## 人工节点批准证据（legacy 九节点 / 仍配置 check.type=manual）

非 core3 且仍挂 `check.type=manual` 的节点适用（core3 模板 **无任何** 人工 check）。

1. 只读查询 `dev-cli flow run-detail --run-code <runCode> --json`，读取前置节点的 `handleAction`、`handleOperator`、`handleTime`、`checkResult`；命令失败时 BLOCKED 并写明取证失败原因，不得推定通过。
2. `handleAction=CONTINUE` 或带 `check-confirm APPROVED` 凭证的记录才可作为人工通过证据；报告须记录批准时间与批准人，批准人与执行人为同一人时一并登记。
3. 批准时间必须晚于被批准内容的生成时间；`handleTime` 之后 HEAD、差异指纹或文件清单任一发生变化，审批即失效，回前置节点重新审批。
4. 工作区报告与平台记录冲突时，如实登记冲突，以平台记录加指纹时效判定，不得择一掩盖。
5. 人工批准节点不强制产出 AI 独立检查文件；节点配置了检查 Skill 时，该文件只作为人工批准前的辅助证据，不得替代人工批准。缺少该文件不得单独判阻断，除非节点配置明确要求；节点 `other` 与配置冲突时，按配置冲突记录并列出。
6. 本节只解决取证位置，不降低批准要求：无平台记录且无工作区批准件时仍为 BLOCKED（**仅适用于仍要求人工 check 的 legacy 节点**）。

## 上下文控制
只读取本节点必要的任务字段、设计相关段落、文件差异和证据索引；检查方独立读取实际证据，不继承整段执行会话作为事实。禁止把日志和整库代码反复粘入后续提示词。

## 收尾摘要
用 JSON 对象或等价结构输出：task_no、node_code、run_id、status、gate_result、artifact_paths、code_fingerprint、evidence_paths、issues、requested_next_node、engine_transition_performed=false。只有真正执行并回读的操作可标记成功。

## DEV-00 版本准入（V1.1）

所有开发节点先读取原工作区 dev/<task_no>/DEV-00/dev-workspace.json 和 dev-workspace-review.md，确认当前任务、产品、真实修改Version、映射摘要及独立检查PASS。前提缺失必须BLOCKED，不能沿用老任务清单。
工作区可以包含多个独立Git仓库；按清单中的真实repo_path执行命令，禁止把工作区根目录当作唯一仓库。每个仓库匹配明确的Version映射和任务分支。后续节点不自行切换分支；当前分支或Version漂移则停止。
DEV-01首次基线HEAD匹配DEV-00；DEV-02至07代码可以在获批范围内改变，但必须追溯基线与当前内容指纹。DEV-06允许审批对应的实际提交使HEAD演进，记录commit及父提交，不把正常提交误判为切错版本。异常HEAD变化必须追查，不自动reset。
首期effective_workspace必须等于原授权工作区；不要创建worktree后假定后续会切换。需要新目录时先阻断，实际客户端重绑及全部前置节点验证后再启动适配流程。
节点名称、skill、输入输出、execute.prompt和other等实际提示词互相矛盾时BLOCKED并列出冲突，不按旧职责执行，也不修改客户端生成文件掩盖问题。
