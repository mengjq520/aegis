# 业务说明 — CASE-XBRL-003

## 章节 6843

- 名称：基金运作综合费用测算
- 在实例目录中以 tuplePid=6843 标识
- baseline（fc36db9 之前）现有 inherit 逻辑**明确排除** 6843 章节参与部分 inherit 过滤

## 既有继承先例

- InstancebaseDto 已有 `sjxxplfInherited` 复选框参数模式（默认 false）
- InstanceInheritService 已有 `inheritThePreviousPeriod` 等继承方法
- 新建报告流程：`generateInstance` → 自动计算 → （可选）继承

## 层面概念

- **总层面**：gradeSegment 为空
- **分级层面**：gradeSegment 有值，与分级目录一致
