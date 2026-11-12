# Requirement Model — CASE-XBRL-003 (REQ-U1-001)

## 业务目标

产品资料概要/概要更新新建报告时，支持【基金运作综合费用测算】（tuplePid=6843）章节继承上期。

## 已确认变更

| ID | 摘要 |
|----|------|
| RQ-01 | 新建界面新增可选复选框，默认不勾选 |
| RQ-02 | 勾选后仅继承 tuplePid=6843 |
| RQ-03 | 分级/总层面粒度；继承不到保留本期计算 |
| RQ-04 | 配对键 elementId+tuplePid+gradeSegment+period+transform |

## 范围

- 报告类型：产品资料概要、产品资料概要更新
- 章节：6843 基金运作综合费用测算
- 场景：新建报告实例时章节继承

## Unknown

- UK-01：具体适用产品/客户范围
- UK-02：U_RMB→U_CNY 单位换算边界

## 隔离声明

未读取 report-diff、field-mapping、Impact Golden、最终 Patch。
