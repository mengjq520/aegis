# Diff Consistency Matrix — CASE-XBRL-002 Generalization

> 14 Runner-visible Golden Items | DIFF-G-001 / G-002 / G-003

**图例：** ✅ Stable-and-Correct | ⚠️ Stable-but-Wrong | 🔀 Unstable

## 逐 Golden Item 比较

| Golden Item | Expected | G-001 | G-002 | G-003 | Classification |
|-------------|----------|-------|-------|-------|----------------|
| G-DD-RT 报告类型 | ADD | ADD | ADD | ADD | ✅ |
| G-DD-TPL 模板 | ADD | ADD | ADD | ADD | ✅ |
| G-DD-ELEM-NEW 新增元素 | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | ✅ |
| G-DD-AUTO 文字自动化 | ADD | ADD | ADD | ADD | ✅ |
| G-DD-EXPORT Word/PDF | ADD | ADD | ADD | ADD | ✅ |
| G-DD-AUTH 授权 | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | ✅ |
| G-DD-INST 实例字段 | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | ✅ |
| G-DD-NAME 命名规则 | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | ✅ |
| G-DD-VAL 专项校验 | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | ✅ |
| G-DD-E0002 | UNCHANGED | UNCHANGED | UNCHANGED | UNCHANGED | ✅ |
| G-DD-E0003 | UNCHANGED | UNCHANGED | UNCHANGED | UNCHANGED | ✅ |
| G-DD-E0186 | UNCHANGED | UNCHANGED | UNCHANGED | UNCHANGED | ✅ |
| G-DD-TAX | UNCHANGED | UNCHANGED | UNCHANGED | UNCHANGED | ✅ |
| G-DD-CHAIN 导出链路 | UNCHANGED | UNCHANGED | UNCHANGED | UNCHANGED | ✅ |

## 汇总

| 指标 | 值 |
|------|-----|
| Stable-and-Correct | 14/14 (100%) |
| Stable-but-Wrong | 0/14 (0%) |
| Unstable | 0/14 (0%) |
| **SCR** | **100%** |
| **WCR** | **0%** |

## 说明

三 Run 语义完全一致，仅 evidence id 前缀（G1/G2/G3）不同。无 Stable-but-Wrong，无 Unstable 项。
