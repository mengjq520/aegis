# CASE-XBRL-001

## 1. CASE-XBRL-001 是什么

第一个可重复执行、可评分、可回归的 XBRL Report Engineering Golden Case。  
验证 AI 能否从真实需求分析出 **[1703]/[1704] 申赎份额** 的报表工程变更（取数逻辑 + mapping + 影响范围）。

## 2. 为什么选择此案例

- 真实生产需求（汇丰晋信 202607131539 + 202607211389）
- Git 单 commit 可隔离（baseline 可靠）
- 中等复杂度：2 核心元素 + 公式 + 数据映射 + 客户个性化
- 代表 XBRL 报表工程典型场景（DatasetFunc 取数，非改字）

## 3. 案例对应哪个真实需求

| 字段 | 值 |
|------|-----|
| 任务 | T202608240450-1 |
| 需求 | 202607131539（主）、202607211389（保险产品） |
| 客户 | 汇丰晋信（16510） |
| 版本 | XBRL6.0V202601.00.000 |

## 4. baseline 如何恢复

```bash
cd /Users/mengjq/2.MyProject/gitlab/hundsun/xbrl6.0/XBRL-BUSAREA/xbrl-report
git checkout fc36db9aaae37c03b3644c2310461c2bbc31d4cf
```

详见 `baseline/baseline.yaml`、`baseline/README.md`。

## 5. AI 运行时允许读取什么

**Allowed for Runner:**

- `requirement.md`
- `input/**`
- `baseline/**`

## 6. AI 禁止读取什么

**Forbidden for Runner:**

- `expected/**`（含 code-diff、mapping、report、validation）

**assertions.yaml：**

- Runner 可读断言 id / category / description / weight
- Eval Engine **不得**向 Runner 暴露 assertions 内嵌的标准答案（答案在 expected/）

## 7. 如何运行未来 Eval

```text
Phase: analysis-only（见 case.yaml execution）
Input:  requirement.md + input/** + baseline/**
Output: 结构化分析报告（元素、mapping、影响、风险）
Score:  assertions.yaml 加权（100 分，pass ≥ 80）
Engine: 待建设
```

## 8. expected 的来源

| 资产 | 来源 |
|------|------|
| code-diff/actual.patch | `git diff fc36db9aaa..5dbab97f70` |
| mapping/field-mapping.yaml | Git diff + dev-hub T202608240450-1 设计说明 |
| report/* | **MISSING** |
| validation/expected-validation-result.json | **MISSING** |

## 9. 当前 Case 已知限制

1. 需求附件 RAR 未获取
2. 无最终 XBRL/XML/Excel Golden 输出
3. 需求第 2 点（多币种 A 类汇总）不在本任务实现范围
4. Case 存框架仓，baseline 指向外部 xbrl-report 业务仓

## 10. Case 是否具备完整 Golden Answer

| 维度 | 状态 |
|------|------|
| 原始需求 | ✅ |
| Baseline | ✅ |
| Code Diff | ✅ |
| Field Mapping | ✅ |
| 报表/XML 产物 | ❌ MISSING |
| 校验结果 | ❌ MISSING |

**综合：可用于 analysis-only Eval；report 数值级回归待补料。**
