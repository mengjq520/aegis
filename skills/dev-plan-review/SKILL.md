---
disable-model-invocation: true
name: dev-plan-review
type: problem
description: 独立核验 DEV-02 编码计划（dev-plan.md 内任务清单与验收矩阵）的完整性和可判定性；用于编码前 AI 计划门禁，PASS 即允许进入 DEV-03，不重写计划。
version: 1.0.0
status: active
responsibility: 在开始编码前独立判定计划文件是否齐备、验收项与任务是否双向映射、每项验收能否被未参与的人判定通过或失败、是否存在模糊措辞与越界范围
risk: medium
triggers:
  - 效能平台 DEV-02 检查节点调用
  - 用户要求复核编码计划、任务清单或验收矩阵
inputs:
  - dev-plan.md 的真实路径（单文件内须含任务清单与验收矩阵；若仍存在独立 task-list/acceptance-matrix 则一并读）
  - 任务正文、需求正文与验收标准
  - DEV-01 的 dev-readiness.md
outputs:
  - dev-plan-review.md
boundaries:
  - 不重写执行方计划文件，不补做设计
  - 不代替业务方范围决策；本 Skill PASS 即计划门禁满足，下游可进入 DEV-03
  - 不把缺失或未验证的验收项判为通过
failure_codes:
  - PLAN_MISSING
  - AC_UNMAPPED
  - TASK_UNVERIFIABLE
  - VAGUE_CRITERIA
  - PLACEHOLDER_LEFT
  - SCOPE_UNDEFINED
gates:
  - platform-check-return-protocol
---

# 编码计划 · 独立复核

先读取 [共同契约](../../workflows/policies/dev-node-contract.md)，严格核对当前节点 `DEV-02` 的职责和输入。当前节点配置与事实不一致时说明冲突并停止相关操作，不静默迁移到其他阶段。

## 判定口径（强制）

- 只判计划产物是否可执行、可验收：文件是否齐备、映射是否闭合、验收项是否可判定、措辞是否具体。
- 不判"方案是否最优"、不重做设计。本复核只判计划是否可执行、可验收；PASS 即计划门禁通过，无需人工待办。
- 证据不足记 BLOCKED；**已证实**的验收项冲突、任务不可验证或范围遗漏记 FAIL。
- 计划写得漂亮不构成通过理由：每一项验收都必须能让未参与的人只看矩阵就判 pass/fail。

## 执行步骤

1. 独立建立检查上下文：读取任务正文与验收标准、`dev-readiness.md`、`dev-plan.md`（及存在的独立清单/矩阵文件）；核对 task_no、node_code、run_id、仓库、分支与文件内容指纹，不采信执行会话摘要。
2. 核验文件齐备与身份一致：`dev-plan.md` 真实存在且可读，任务号、修改版本、仓库与 DEV-01 结论一致；文档内不得残留未替换变量、`TODO`、`待补充`、`TBD` 或空标题表格。
3. 核验双向映射：每条需求验收项都能在计划内验收矩阵找到唯一验收 ID，并能追溯到任务清单至少一个任务；每个任务都能反查到一个或多个验收 ID。任一方向断裂 → FAIL（`AC_UNMAPPED`）。
4. 核验验收可判定性：每项须有前置条件、输入、操作、期望结果、证据要求。期望结果写成"正确""正常""完善""待定""合理""优化"等无法证伪的措辞，或缺少可执行的验证命令/检查方式 → FAIL（`VAGUE_CRITERIA`）。
5. 核验任务可独立完成：每个任务须有目标、修改或新增文件、依赖 ID、实施步骤、验证命令、风险与初始状态；依赖关系无环。声称"已有"的文件须实际存在，不存在却未标"计划新建" → FAIL（`TASK_UNVERIFIABLE`）。
6. 核验范围边界：`dev-plan.md` 须写明范围、非目标、兼容影响与回滚思路。计划任务超出任务正文授权范围，或缺少非目标导致范围不可判定 → FAIL（`SCOPE_UNDEFINED`）。
7. 输出 `dev-plan-review.md`，含 task_no、node_code、run_id、被检查文件指纹、逐项核对表、问题清单、结论与建议下一节点。只读执行，不修改计划文件与业务代码。

## 结论规则

| 结论 | 条件 |
| --- | --- |
| PASS | 计划文件齐备（至少 dev-plan.md）、映射双向闭合、每项验收可判定、任务可独立完成、范围与非目标明确 |
| FAIL | 已证实映射断裂、验收不可判定、任务不可验证、范围越界或残留占位符 |
| BLOCKED | 计划文件或上游 DEV-01 产物缺失、不可读、版本不一致，或需求正文缺失导致范围无法核对 |

上游未 PASS 属前提缺失，记 BLOCKED，不记 FAIL。

## 交付要求

输出到 `dev/<task_no>/DEV-02/`：`dev-plan-review.md`。按 [报告模板](assets/report-template.md) 形成真实报告；复制模板后用实际值替换，不保留占位符冒充已完成。

检查只写独立检查报告，不覆盖执行方的 `dev-plan.md`。

## 平台检查返回协议（强制）

本 Skill 由效能平台工作流作为 `check` 节点调用，最终回复必须输出以下 JSON，不得只给自然语言：

```json
{"result": "SUCCESS|FAILED", "status": "PASS|BLOCKED|FAIL", "path": "<检查报告真实路径>", "blockers": ["<阻断原因>"], "reason": "<一句话结论>"}
```

- `result` 只允许 `SUCCESS` / `FAILED`。
- `FAILED` 仅用于：本节点要求的 `dev-plan-review.md` 没有生成或无法读取。
- 结论为 `PASS`、`BLOCKED`、`NEEDS_CONFIRMATION`、`待确认` 时，一律返回 `result: "SUCCESS"`，真实结论写入 `status`，阻断原因逐条写入 `blockers`。
- 严禁因为「不通过」「存在阻断」「需要人工确认」而返回 `FAILED`：引擎会把 `FAILED` 当作节点执行错误并中断流程。
