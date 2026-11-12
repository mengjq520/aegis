# Planning Intervention Item Comparison — CASE-XBRL-002 STEP 06-I

> 21 planner-visible Semantic Change Units | Golden vs Control vs Treatment

| Semantic Unit | Golden | Control (G-001/002/003) | Treatment (I-001/002/003) | Classification |
|---------------|--------|-------------------------|---------------------------|----------------|
| txbrl_catalog_info | CONFIGURE | CONFIGURE / CONFIGURE / CONFIGURE | CONFIGURE / CONFIGURE / CONFIGURE | UNCHANGED_CORRECT |
| CatalogInfoServiceImpl | MODIFY | VERIFY / MODIFY / MODIFY | MODIFY / MODIFY / MODIFY | **IMPROVED** |
| txbrl_template_info | CONFIGURE | CONFIGURE / CONFIGURE / CONFIGURE | CONFIGURE / CONFIGURE / CONFIGURE | UNCHANGED_CORRECT |
| txbrl_template_detail | CONFIGURE | CONFIGURE / CONFIGURE / CONFIGURE | CONFIGURE / CONFIGURE / CONFIGURE | UNCHANGED_CORRECT |
| TemplateServiceImpl | VERIFY_ONLY | VERIFY / VERIFY / VERIFY | VERIFY / VERIFY / VERIFY | UNCHANGED_CORRECT |
| TemplateAtomImpl | MODIFY | VERIFY / MODIFY / VERIFY | MODIFY / MODIFY / MODIFY | **IMPROVED** |
| TextAutomateServiceImpl | UNKNOWN | UNKNOWN / UNKNOWN / VERIFY | UNKNOWN / UNKNOWN / UNKNOWN | **IMPROVED** |
| txbrl_instancebase | MODIFY | MODIFY / MODIFY / UNKNOWN | MODIFY / MODIFY / MODIFY | **IMPROVED** |
| InstancebaseServiceImpl | MODIFY | VERIFY / MODIFY / MODIFY | MODIFY / MODIFY / MODIFY | **IMPROVED** |
| InstanceServiceImpl | MODIFY | MODIFY / MODIFY / VERIFY | MODIFY / MODIFY / MODIFY | **IMPROVED** |
| 临时公告导出入口 | VERIFY_ONLY | VERIFY / VERIFY / VERIFY | VERIFY / VERIFY / VERIFY | UNCHANGED_CORRECT |
| 导出/预览链路 | VERIFY_ONLY | VERIFY / VERIFY / VERIFY | VERIFY / VERIFY / VERIFY | UNCHANGED_CORRECT |
| DocxPreview | VERIFY_ONLY | VERIFY / VERIFY / VERIFY | VERIFY / VERIFY / VERIFY | UNCHANGED_CORRECT |
| Word 模板部署 | UNKNOWN | UNKNOWN / UNKNOWN / ADD | UNKNOWN / UNKNOWN / UNKNOWN | **IMPROVED** |
| 通用元素 0002/0003/0186 | VERIFY_ONLY | VERIFY / VERIFY / VERIFY | VERIFY / VERIFY / VERIFY | UNCHANGED_CORRECT |
| 新元素 IndexNo | UNKNOWN | UNKNOWN / UNKNOWN / UNKNOWN | UNKNOWN / UNKNOWN / UNKNOWN | UNCHANGED_CORRECT |
| report_module_authorization | UNKNOWN | UNKNOWN / UNKNOWN / UNKNOWN | UNKNOWN / UNKNOWN / UNKNOWN | UNCHANGED_CORRECT |
| 命名规则 | UNKNOWN | UNKNOWN / UNKNOWN / UNKNOWN | UNKNOWN / UNKNOWN / UNKNOWN | UNCHANGED_CORRECT |
| 专项校验 scope | UNKNOWN | UNKNOWN / UNKNOWN / UNKNOWN | UNKNOWN / UNKNOWN / UNKNOWN | UNCHANGED_CORRECT |
| xbrl_taxonomy | NO_CHANGE | NO_CHANGE / NO_CHANGE / NO_CHANGE | NO_CHANGE / NO_CHANGE / NO_CHANGE | UNCHANGED_CORRECT |
| TxbrlCatalogInfoMapper | VERIFY_ONLY | VERIFY / VERIFY / VERIFY | VERIFY / VERIFY / VERIFY | UNCHANGED_CORRECT |

## Summary

| Classification | Count |
|----------------|------:|
| IMPROVED | **7** |
| UNCHANGED_CORRECT | **14** |
| REGRESSED | **0** |
| UNCHANGED_WRONG | **0** |
| NEW_ERROR | **0** |
| NOT_EVALUABLE | **0** |

## Key Observations

- 7 项 IMPROVED 全部对应 STEP 06-G 确认的 Capability Gap（possibly_impacted 校准 + unknown 边界）
- 14 项 UNCHANGED_CORRECT — Control 三 Run 全对项在 Treatment 中全部保留
- Treatment 三 Run 语义完全一致（SCR=100%），无 Stable-but-Wrong
