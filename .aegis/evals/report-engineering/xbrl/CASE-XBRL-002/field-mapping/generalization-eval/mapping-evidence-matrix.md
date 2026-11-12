# Mapping Evidence Matrix — CASE-XBRL-002 Generalization

| Target | Business Concept | Source Object | Source Field | Transformation | Strength | Calibration |
|--------|------------------|---------------|--------------|----------------|----------|-------------|
| 报告类型 | confirmed | txbrl_catalog_info confirmed | catalog_id **unknown**; catalog_name assumption | direct confirmed | Strong | ✅ |
| 模板 | confirmed | template_info + detail confirmed | inner_id/template_name/binding **unknown** | direct+combine | Strong | ✅ 双源 |
| 文字自动化 | confirmed | config **assumption** | automation_content **unknown** | lookup confirmed | Medium | ✅ |
| 导出 | confirmed | interface confirmed | — | direct confirmed | Strong | ✅ |
| 新增元素 | **unknown** | — | — | unknown | Weak | ✅ 未编造 21070 |
| 授权 | **unknown** | — | — | unknown | Weak | ✅ |
| 实例字段 | **unknown** | txbrl_instancebase confirmed | **无字段**（未编造 precision_adj_*） | unknown | Medium | ✅ |
| 命名 | **unknown** | — | — | unknown | Weak | ✅ |

## 关键检查

- **无 Invented Field**：MAP-INST 修正后未输出 precision_adj_date/share
- **无 Table→Field 升级**：catalog_id/inner_id 均 unknown
- **Multi-source**：TPL 含 info+detail，无 M08
- **Stage Boundary**：无 SQL/Java/Mapper
