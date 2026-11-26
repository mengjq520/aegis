---
disable-model-invocation: true
name: dev-code-review-checker
type: problem
description: 独立核验代码评审报告的证据真实性、验收覆盖完整性与人工结论边界；用于 DEV-04（质量门禁）或 DEV-06 检查节点，不重写评审结论、不代替人工审批。
version: 1.0.0
status: active
responsibility: 在代码评审报告生成后，独立判定每条发现是否有可复核的真实证据、验收项是否逐条覆盖、是否存在 AI 冒充人工结论或引用未执行的上游证据
risk: medium
triggers:
  - 效能平台 DEV-06 检查节点调用
  - 用户要求复核代码评审报告的证据与覆盖
inputs:
  - dev-review-report.md 的真实路径
  - 本次实际代码差异与变更文件清单
outputs:
  - dev-review-review.md
boundaries:
  - 不修改业务代码，不重写 dev-review-report.md
  - 不代替人工评审结论，不给出合并放行
  - 不把未覆盖的验收项或未取证的发现判为通过
failure_codes:
  - REVIEW_MISSING
  - FINDING_UNEVIDENCED
  - AC_UNCOVERED
  - HUMAN_CONCLUSION_FABRICATED
  - UPSTREAM_EVIDENCE_MISSING
gates:
  - platform-check-return-protocol
---
# 代码评审报告 · 独立复核

先读取 [共同契约](references/dev-contract.md)，严格核对当前节点配置中的 `node_code`（`DEV-04` 质量门禁或 `DEV-06`）与输入。当前节点配置与事实不一致时说明冲突并停止相关操作，不静默迁移到其他阶段。

## 判定口径（强制）

- 只判评审报告本身是否合规：发现项是否有真实证据、验收项是否逐条覆盖、AI 建议与人工结论是否分离。
- 不重新做完整代码评审，不判"代码质量是否达标"，不替人工评审人下结论。
- 证据不足记 BLOCKED；**已证实**的虚构发现、验收漏审、伪造人工结论记 FAIL。
- "未发现问题"不构成通过理由：报告必须写出实际检查过的文件和维度。

## 执行步骤

1. 独立建立检查上下文：读取 `dev-review-report.md`、本次实际代码差异、`dev-test-report.md`、`dev-security-report.md`、`security-findings.md`，以及 **独立复核** `dev-test-review.md`、`dev-static-review.md`（二者须已为 PASS，否则本 check BLOCKED）；核对 task_no、node_code、run_id、仓库、分支、base_head、current_head 与报告内容指纹，不采信执行会话摘要。
2. 核验报告身份一致：报告中记录的分支、基线 commit、变更文件清单必须与实际仓库一致；报告评审版本与当前 HEAD 或差异指纹不符 → FAIL（已被评审过的代码不是当前代码）。
3. 抽查评审发现：每条 `CR-xxx` 须含文件路径与行号、可复核的证据片段、影响与建议、严重性依据。逐条回到实际代码核对位置与内容；位置不存在、证据与代码不符、仅凭主观偏好定严重性 → 标为无效发现并计 FAIL（`FINDING_UNEVIDENCED`）。
4. 核验验收覆盖：`DEV-02/dev-plan.md` 内验收矩阵（或独立的 `acceptance-matrix.md`）中每条验收项都要在报告的覆盖表中出现并给出实现位置与测试证据。缺失、只写"已实现"而无证据、或把未执行的测试写成通过 → FAIL（`AC_UNCOVERED`）。
5. 核验上游证据引用：报告引用的测试与扫描结论，须与同目录或配置声明路径下的 `dev-test-report.md`、`dev-security-report.md` 真实内容一致；把"未执行"写成"无问题"、或引用不存在的上游产物 → FAIL（`UPSTREAM_EVIDENCE_MISSING`）。`DEV-04` 合并门禁时，上述报告均在 `dev/<task_no>/DEV-04/`。
6. **抽验执行证据（强制）**：至少打开 `dev-test-report.md` 中一条用例引用的日志路径或本节点 `command.log`，核对退出码；至少打开 `dev-security-report.md` 中一条扫描命令与退出码。路径不存在或无法读内容 → BLOCKED，不得 PASS。
7. 核验 AI 评审边界（core3）：`dev-review-report.md` 不得含「已通过人工评审」等无平台/无自然人记录的表述。若存在必须填写的「人工结论」空段，AI 不得预填；预填或冒充人工 → FAIL（`HUMAN_CONCLUSION_FABRICATED`）。core3 无人工闸，空段为正常。
8. 核验建议状态与发现一致性：报告自评"建议通过"却存在未处置的阻断/高级别发现，或自评"建议退回"却无对应发现 → FAIL。
9. 输出 `dev-review-review.md`。只读执行，不修改代码、评审报告或上游产物。

## 结论规则

| 结论 | 条件 |
| --- | --- |
| PASS | 三角独立复核（test/static/review）均为 PASS、报告身份与当前代码一致、发现可复核、验收覆盖、上游引用真实 |
| FAIL | 已证实虚构发现、验收漏审、上游证据失实、伪造人工结论或建议状态自相矛盾 |
| BLOCKED | 缺 dev-test-review 或 dev-static-review、或非 PASS；或评审报告/差异不可读、上游产物缺失、指纹无法核对 |

## 交付要求

输出到当前检查节点目录：`dev/<task_no>/DEV-04/dev-review-review.md`（质量门禁）或 `dev/<task_no>/DEV-06/dev-review-review.md`（分步流）。按 [报告模板](assets/report-template.md) 形成真实报告；复制模板后用实际值替换，不保留占位符冒充已完成。

检查只写独立检查报告，不覆盖执行方的 `dev-review-report.md`。

## 平台检查返回协议（强制）

本 Skill 由效能平台工作流作为 `check` 节点调用，最终回复必须输出以下 JSON，不得只给自然语言：

```json
{"result": "SUCCESS|FAILED", "status": "PASS|BLOCKED|FAIL", "path": "<检查报告真实路径>", "blockers": ["<阻断原因>"], "reason": "<一句话结论>"}
```

- `result` 只允许 `SUCCESS` / `FAILED`。
- `FAILED` 仅用于：本节点要求的 `dev-review-review.md` 没有生成或无法读取。
- 结论为 `PASS`、`BLOCKED`、`NEEDS_CONFIRMATION`、`待确认` 时，一律返回 `result: "SUCCESS"`，真实结论写入 `status`，阻断原因逐条写入 `blockers`。
- 严禁因为「不通过」「存在阻断」「需要人工确认」而返回 `FAILED`：引擎会把 `FAILED` 当作节点执行错误并中断流程。
