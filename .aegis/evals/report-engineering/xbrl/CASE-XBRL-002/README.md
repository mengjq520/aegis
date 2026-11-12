# CASE-XBRL-002

## 1. 是什么

第二个 XBRL Report Engineering **Generalization Validation Case**。  
验证 `xbrl-requirement-understanding v0.2` 在 **ADD 型**需求（新增报告类型 + 新增元素 + 新模板）上的泛化能力。

**dataset_role: validation** | **skill_training_allowed: false**

## 2. 真实需求

| 字段 | 值 |
|------|-----|
| Story | **202508264223** |
| Task | **T202606012306** |
| 客户 | 国泰君安资管（67020） |
| 版本 | XBRL6.0V202503.03.000 |

## 3. 与 CASE-XBRL-001 差异

| 维度 | CASE-XBRL-001 | CASE-XBRL-002 |
|------|---------------|---------------|
| 变更类型 | MODIFY 已有元素取数 | **ADD** 报告类型/元素/模板 |
| 报告 | 开放式基金定期报告 | **临时公告** |
| 元素 | 1703/1704 修改 | **21070 新增** + 0002/0003/0186 复用 |
| 核心问题 | DatasetFunc 取数逻辑 | Catalog/Template/Instance 全链路 |
| 客户 | 汇丰晋信 | 国泰君安资管 |

## 4. Baseline 恢复

```bash
cd /Users/mengjq/2.MyProject/gitlab/hundsun/xbrl6.0/XBRL-BUSAREA
git checkout 4a199b4848c6724d1857824a0fcb3f9155dc3cae
```

## 5. Runner 权限

**Allowed:** `requirement.md`, `input/**`, `baseline/**`  
**Forbidden:** `expected/**`, assertions 内嵌答案

## 6. Golden 来源

| 资产 | 来源 | 状态 |
|------|------|------|
| code-diff/actual.patch | Git feature-scoped diff | ✅ |
| mapping/field-mapping.yaml | commits + 100402.sql | ✅ |
| report/* | — | ❌ MISSING |
| validation/* | — | ❌ MISSING |

## 7. Case Quality

| 维度 | 分数 |
|------|------|
| A. Source Completeness | 78 |
| B. Baseline Reliability | 86 |
| C. Golden Reliability | 88 |
| D. Repeatability | 84 |
| E. Representativeness | 94 |
| **总分** | **86 / 100 — USABLE** |

## 8. Golden Leakage Review

**PASS** — 详见下方审查表。

| # | 检查项 | 结果 |
|---|--------|------|
| 1 | 最终 Mapping 泄漏 | ✅ PASS |
| 2 | 最终实现代码泄漏 | ✅ PASS |
| 3 | 新增元素 21070 / Catalog FC900010 泄漏 | ✅ PASS |
| 4 | 实例字段 precision_adj_* 泄漏 | ✅ PASS |
| 5 | 最终报表输出泄漏 | ✅ PASS |
| 6 | 设计说明/SQL 泄漏 | ✅ PASS |

`input/` 仅含需求级处理方向；21070、FC900010、100402、字段名均仅在 `expected/`。

## 9. 已知限制

1. 需求 Word/PDF 附件本地 MISSING
2. 无 Golden XBRL/XML/PDF 产物
3. develop 分支 feature 提交间有其他 merge；使用 feature-scoped patch
4. dev-hub `get_task_info(T202606012306)` 返回空（以 Git commit 消息补全设计细节）

## 10. Generalization Validation 就绪

**满足条件** — Quality ≥ 80，与 CASE-001 问题类型显著不同，Golden/Baseline 可信，Input 无泄漏。
