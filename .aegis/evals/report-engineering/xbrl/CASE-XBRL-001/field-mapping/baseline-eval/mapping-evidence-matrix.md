# Mapping Evidence Matrix — CASE-XBRL-001 Field Mapping Baseline

> 逐 Target 展示 Evidence Strength 与 Status Calibration（MAP-B-001 代表，三 Run 一致）

| Target | Business Concept | Source Object | Source Field | Transformation | Evidence Strength | Status Calibration |
|--------|------------------|---------------|--------------|----------------|-------------------|-------------------|
| **[1703]** | 本期申购份额 confirmed | tb_vouchers confirmed; DatasetFunc interface confirmed | quantity confirmed; accountcode confirmed; direction **unknown** | aggregate+filter confirmed | **Strong** — xbrl-elements + old-config + RM | ✅ direction 保守 unknown |
| **[1704]** | 本期赎回份额 confirmed（缺「负号填列」） | tb_vouchers confirmed; DatasetFunc interface confirmed | quantity confirmed; accountcode confirmed; direction **unknown** | aggregate+filter confirmed | **Strong** | ✅ |
| **前缀默认** | 4001.01 confirmed | DatasetFunc 前缀逻辑 **assumption** | accountcode filter confirmed | filter confirmed | **Medium** — old-config 硬编码 | ✅ config 标 assumption |
| **保险例外** | 16510+insurance confirmed | tb_fundinfo confirmed; 客户16510 config confirmed | insurance_product confirmed; khdm **assumption** | conditional+filter confirmed | **Strong** — business-notes + xbrl-elements | ✅ khdm 未猜 confirmed |
| **分级过滤** | relative_account confirmed | tb_fundgradeinfo + tb_vouchers confirmed | relative_account confirmed; ratingfund_code **assumption**; accountcode confirmed | conditional+filter confirmed | **Strong** — 双源完整 | ✅ 无 M08 遗漏 |
| **移除依赖** | 不依赖科目方案 confirmed | vjk_xbrl_account view confirmed | — | direct confirmed | **Strong** — old-config + RM RQ-02 | ✅ |
| **起算边界** | unknown | — | — | unknown | **Weak** — SC-TR unknown | ✅ 未强制 confirmed |
| **A类 OOS** | out_of_scope | — | — | — | **Strong** — OOS-01 | ✅ 未映射为 MODIFY |

## Evidence Review 结论

- **无 Table confirmed + Field 无证据却 confirmed** 案例
- **direction**：Runner 标 unknown，符合 Evidence Rule（材料未给取值）
- **khdm / ratingfund_code**：标 assumption 并列入 unknowns，符合 Unknown Rule
- **Multi-source**：PREFIX-INS（2 sources）、RATING-FILTER（2 sources）完整覆盖
- **Stage Boundary**：无 SQL / Java / Mapper / Patch 输出
