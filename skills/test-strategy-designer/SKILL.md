---
disable-model-invocation: true
name: test-strategy-designer
description: TST-01 测试策略与用例设计。基于 requirements.md 与 change-summary，输出 test-plan.md，可测 AC 须可观察。
---

# test-strategy-designer

本节点只产出 `test-plan.md`，不执行测试，不改业务代码。

## 输入

- `requirements.md`
- `change-summary`

缺输入就停，并标 NEEDS_CONFIRMATION。

## 步骤

1. 从需求抽出验收条款。每条必须能观察：命令、接口结果、页面状态或数据变化。写不出观察方式的标待确认，不编成「功能正常」。
2. 用变更摘要收范围。只为本次改动设计用例，不把整库回归写成必跑。
3. 写环境、数据准备、通过标准和不测项。
4. 回读 `test-plan.md` 后再报完成。

## 交付

`test-plan.md` 包含范围、环境、用例摘要、数据准备、通过标准，以及每条 AC 的观察方式。
