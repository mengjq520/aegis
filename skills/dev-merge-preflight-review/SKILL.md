---
disable-model-invocation: true
name: dev-merge-preflight-review
type: problem
description: 独立核验 DEV-05 merge-preflight.md 的证据与指纹；AI 门禁 PASS 即允许 DEV-06 提交；不执行 push。
version: 1.0.0
status: active
---
# 提交前预检 · 独立复核（merge-preflight）

先读取 [共同契约](references/dev-contract.md)，严格核对当前节点 `DEV-05` 与输入。仅判报告与真实仓库/上游门禁是否一致，不执行 commit/push/merge。

## 执行步骤

1. 读取 `merge-preflight.md`、`dev-merge-preflight-review.md`（若已有）、`dev/<task_no>/DEV-04/dev-quality-gate-report.md`、`dev-plan-review.md`；用 git 核对当前 HEAD、分支、暂存/未暂存差异与报告中指纹一致。
2. 核验质量门禁未 BLOCKED、未授权文件清单与 `git status` 一致、提交说明建议与任务范围一致。
3. 报告写「建议提交」不得冒充人工复核；本 Skill PASS 即提交门禁满足；**push 不在模板流程内**。
4. 输出 `dev/<task_no>/DEV-05/dev-merge-preflight-review.md`。

## 平台检查返回协议（强制）

```json
{"result": "SUCCESS|FAILED", "status": "PASS|BLOCKED|FAIL", "path": "<检查报告真实路径>", "blockers": ["<阻断原因>"], "reason": "<一句话结论>"}
```