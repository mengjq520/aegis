---
disable-model-invocation: true
name: dev-static-review
type: problem
description: 独立核验 DEV-05 静态检查与依赖风险扫描的真实性、范围有效性和未处置风险；用于静态检查复核，不把未执行当通过、不修改业务代码。
version: 1.0.0
status: active
responsibility: 在静态检查与依赖扫描执行后，独立判定扫描是否真实执行、范围是否覆盖全量变更、未处置风险是否阻断
risk: medium
triggers:
  - 效能平台 DEV-04 合并门禁或 DEV-05 检查节点调用
  - 用户要求复核静态检查或依赖扫描结论
inputs:
  - dev-security-report.md 与 security-findings.md 的真实路径
  - 本次代码差异与依赖声明
outputs:
  - dev-static-review.md
boundaries:
  - 不修改业务代码，不重写执行方报告
  - 不代替人工审批，不执行合并或提交
  - 不把未执行或证据缺失判为通过
failure_codes:
  - SCAN_NOT_EXECUTED
  - SCOPE_INCOMPLETE
  - EVIDENCE_MISSING
  - UNRESOLVED_BLOCKER
gates:
  - platform-check-return-protocol
---
# 静态检查与依赖风险扫描 · 独立复核

先读取 [共同契约](references/dev-contract.md)，严格核对当前节点配置中的 `node_code`（`DEV-04` 合并门禁或 `DEV-05`）与输入。当前节点配置与事实不一致时说明冲突并停止相关操作，不静默迁移到其他阶段。

## 判定口径（强制）

- 只判本节点产物是否合规：扫描是否真实执行、范围是否有效、发现项是否有证据、阻断项是否处置。
- 不判"任务是否完成"、不判"代码质量是否达标"、不重复上游节点的结论。上游未 PASS 属于前提缺失，记 BLOCKED，不记 FAIL。
- 证据不足记 BLOCKED；**已证实**的漏扫、范围不全或未处置阻断项记 FAIL。两者不得互换。
- 报告中"未发现问题"不构成通过理由，必须附执行证据。

## 执行步骤

1. 独立建立检查上下文：读取 DEV-03 的实际代码差异与文件清单、DEV-04 的 `dev-test-report.md`、DEV-05 的 `dev-security-report.md` 与 `security-findings.md`；核对 task_no、node_code、run_id、仓库、分支、HEAD 和报告内容指纹，不采信执行会话的摘要。
2. 核验扫描是否真实执行：工具名称、脱敏命令、工作目录、工具版本、开始/结束时间、退出码、原始日志路径必须齐备且日志可读取；日志时间须落在本任务执行窗口内。任一项缺失或与报告不符 → BLOCKED，不得以"工具不可用"或"环境受限"推断通过。
3. 核验扫描范围：报告声明的范围必须覆盖本次全部变更文件和受影响的依赖声明；抽查若干变更文件与依赖条目，确认确在范围内。排除生成目录或无关模块的，须写明依据。已证实范围未覆盖全量变更 → FAIL。
4. 核验发现项质量：每条发现须含位置、证据、影响、建议和严重性，严重性不得低于既定规则。发现项与代码/依赖事实对不上的，按无效发现记录并计入结论。
5. 核验未处置风险：未修复项须标注责任节点与重验条件。存在高危漏洞、明文凭据、被禁许可证或安全红线问题且无处置记录 → FAIL，不得 PASS。
6. 只读执行：不修改业务代码、不重写执行报告。确需重跑时，仅在授权非生产环境执行最小必要命令，并记录工作目录、命令、退出码与日志路径。
7. 输出 `dev-static-review.md`，含 task_no、node_code、run_id、检查位置、证据、问题严重性和结论。

## 结论规则

| 结论 | 条件 |
| --- | --- |
| PASS | 扫描真实执行、范围覆盖全量变更、发现项证据成立、无未处置阻断项 |
| FAIL | 已证实漏扫、范围不全、发现项无证据或存在未处置阻断项 |
| BLOCKED | 前置产物缺失、日志不可读、工具链状态无法核实、上游未 PASS |

## 交付要求

输出到当前复核节点目录：`dev/<task_no>/DEV-04/dev-static-review.md`（合并门禁）或 `dev/<task_no>/DEV-05/dev-static-review.md`（分步流）。按 [报告模板](assets/report-template.md) 形成真实报告；复制模板后用实际值替换，不保留占位符冒充已完成。合并门禁时输入报告路径为 `dev/<task_no>/DEV-04/dev-security-report.md`。

检查只写独立检查报告，不覆盖执行方的 `dev-security-report.md` 与 `security-findings.md`。

## 平台检查返回协议（强制）

本 Skill 由效能平台工作流作为 `check` 节点调用，最终回复必须输出以下 JSON，不得只给自然语言：

```json
{"result": "SUCCESS|FAILED", "status": "PASS|BLOCKED|FAIL", "path": "<检查报告真实路径>", "blockers": ["<阻断原因>"], "reason": "<一句话结论>"}
```

- `result` 只允许 `SUCCESS` / `FAILED`。
- `FAILED` 仅用于：本节点要求的 `dev-static-review.md` 没有生成或无法读取。
- 结论为 `PASS`、`BLOCKED`、`NEEDS_CONFIRMATION`、`待确认` 时，一律返回 `result: "SUCCESS"`，真实结论写入 `status`，阻断原因逐条写入 `blockers`。
- 严禁因为「不通过」「存在阻断」「需要人工确认」而返回 `FAILED`：引擎会把 `FAILED` 当作节点执行错误并中断流程。
