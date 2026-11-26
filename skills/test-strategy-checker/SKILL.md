---
disable-model-invocation: true
name: test-strategy-checker
description: TST-01 测试策略检查。核验 test-plan.md 覆盖需求要点，缺证据标 NEEDS_CONFIRMATION。
---

# test-strategy-checker

本节点只产出 `test-plan-check.md`，不改 `test-plan.md`，不执行测试。

## 输入

- `test-plan.md`
- `requirements.md`

## 步骤

1. 重新读需求，列出验收条款。不把计划里的「已覆盖」当成核对结果。
2. 每条 AC 必须在计划里有可观察的通过标准。只有「功能正常」「测试通过」这类句子，记 FAIL。
3. 需求有、计划没写、也没说明不测的，记 NEEDS_CONFIRMATION。
4. 计划写了执行测试或修改代码的步骤时，记 FAIL。本节点的上游只设计用例。

## 交付

`test-plan-check.md` 写 PASS、FAIL 或 NEEDS_CONFIRMATION，并列出 AC、证据和问题。
