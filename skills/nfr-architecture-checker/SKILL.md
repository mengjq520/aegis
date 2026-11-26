---
disable-model-invocation: true
name: nfr-architecture-checker
description: ARC-08 非功能架构检查。核验 nfr.md 与需求/差异分析一致，缺口标 NEEDS_CONFIRMATION。
---

# nfr-architecture-checker

先读 [架构节点共同契约](../../workflows/policies/architecture-node-contract.md) 的检查条款。本节点只产出 `nfr-check.md`，不改 `nfr.md`。

## 输入

- `nfr.md`
- `requirements.md`
- `architecture-diff.md`

## 步骤

1. 重新读需求和差异分析，不把 `nfr.md` 里的「已确认」当成证据。
2. 核对五类条目是否都有来源，或明确标了待确认。无来源又写成确定值的，记 FAIL。
3. 核对数字和配置原文是否一致。不一致记 FAIL。
4. 需求里有、`nfr.md` 没写、也没标未涉及的，记 NEEDS_CONFIRMATION。

## 交付

`nfr-check.md` 写结论 PASS、FAIL 或 NEEDS_CONFIRMATION，并列出条目、证据路径和问题。
