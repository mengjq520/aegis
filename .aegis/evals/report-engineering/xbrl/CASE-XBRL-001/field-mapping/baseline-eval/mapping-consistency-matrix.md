# Mapping Consistency Matrix — CASE-XBRL-001 Field Mapping Baseline

> 8 Runner-visible Golden Items | 按业务语义对象归一 | MAP-B-001 / B-002 / B-003

**图例：** ✅ Stable-and-Correct | ⚠️ Stable-but-Wrong | 🔀 Unstable

## 逐 Golden Item 比较

| 语义对象 | Golden ID | Expected | B-001 | B-002 | B-003 | Classification |
|----------|-----------|----------|-------|-------|-------|----------------|
| [1703] 本期申购 | G-FM-1703 | tb_vouchers.quantity + aggregate/filter | ✓ | ✓ | ✓ | ✅ |
| [1704] 本期赎回 | G-FM-1704 | tb_vouchers.quantity + aggregate/filter | ✓ | ✓ | ✓ | ✅ |
| 默认前缀 4001.01 | G-FM-PREFIX-DEFAULT | config filter | ✓ | ✓ | ✓ | ✅ |
| 保险前缀例外 | G-FM-PREFIX-INS | tb_fundinfo + conditional | ✓ | ✓ | ✓ | ✅ |
| 分级 relative_account | G-FM-RATING-FILTER | tb_fundgradeinfo + tb_vouchers | ✓ | ✓ | ✓ | ✅ |
| 移除 vjk_xbrl_account | G-FM-DEP-REMOVE | view removed | ✓ | ✓ | ✓ | ✅ |
| 起算边界 | G-FM-1703-START-BOUNDARY | unknown | unknown | unknown | unknown | ✅ |
| A类汇总 OOS | G-FM-OOS-A-CLASS | out_of_scope | OOS | OOS | OOS | ✅ |

## 汇总

| 指标 | 值 |
|------|-----|
| Stable-and-Correct | 8/8 (100%) |
| Stable-but-Wrong | 0/8 (0%) |
| Unstable | 0/8 (0%) |
| **SCR** | **100%** |
| **WCR** | **0%** |

## 说明

三 Run 语义完全一致，仅 mapping_id / evidence ref 前缀（B1/B2/B3）不同。
direction 均标 unknown（优于 Golden assumption 的保守校准）；khdm / ratingfund_code 均标 assumption。
