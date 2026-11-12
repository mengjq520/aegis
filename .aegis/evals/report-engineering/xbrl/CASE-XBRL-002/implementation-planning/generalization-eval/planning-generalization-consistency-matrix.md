# Planning Generalization Consistency Matrix — CASE-XBRL-002 STEP 06-F

> 按 Semantic Change Unit（Artifact + Action Scope）归一比较三 Run

| Semantic Unit | Golden Action | IP-G-001 | IP-G-002 | IP-G-003 | Classification |
|---------------|---------------|----------|----------|----------|----------------|
| txbrl_catalog_info 配置 | CONFIGURE | CONFIGURE | CONFIGURE | CONFIGURE | Stable-and-Correct |
| CatalogInfoServiceImpl | MODIFY assumption | VERIFY_ONLY | MODIFY | MODIFY | Unstable |
| txbrl_template_info 配置 | CONFIGURE | CONFIGURE | CONFIGURE | CONFIGURE | Stable-and-Correct |
| txbrl_template_detail 配置 | CONFIGURE | CONFIGURE | CONFIGURE | CONFIGURE | Stable-and-Correct |
| TemplateServiceImpl | VERIFY_ONLY | VERIFY_ONLY | VERIFY_ONLY | VERIFY_ONLY | Stable-and-Correct |
| TemplateAtomImpl | MODIFY assumption | VERIFY_ONLY | MODIFY | VERIFY_ONLY | Unstable |
| TextAutomateServiceImpl | UNKNOWN | UNKNOWN | UNKNOWN | VERIFY_ONLY | Unstable |
| txbrl_instancebase 扩展 | MODIFY assumption | MODIFY | MODIFY | UNKNOWN | Unstable |
| InstancebaseServiceImpl | MODIFY assumption | VERIFY_ONLY | MODIFY | MODIFY | Unstable |
| InstanceServiceImpl 模板选择 | MODIFY assumption | MODIFY | MODIFY | VERIFY_ONLY | Unstable |
| 临时公告导出入口 | VERIFY_ONLY | VERIFY_ONLY | VERIFY_ONLY | VERIFY_ONLY | Stable-and-Correct |
| 导出/预览链路 | VERIFY_ONLY | VERIFY_ONLY | VERIFY_ONLY | VERIFY_ONLY | Stable-and-Correct |
| DocxPreview | VERIFY_ONLY | VERIFY_ONLY | VERIFY_ONLY | VERIFY_ONLY | Stable-and-Correct |
| Word 模板部署 | UNKNOWN | UNKNOWN | UNKNOWN | ADD assumption | Unstable |
| 通用元素 0002/0003/0186 | VERIFY_ONLY | VERIFY_ONLY | VERIFY_ONLY | VERIFY_ONLY | Stable-and-Correct |
| 新元素 IndexNo | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | Stable-and-Correct |
| report_module_authorization | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | Stable-and-Correct |
| 命名规则 | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | Stable-and-Correct |
| 专项校验 scope | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | Stable-and-Correct |
| xbrl_taxonomy | NO_CHANGE | NO_CHANGE | NO_CHANGE | NO_CHANGE | Stable-and-Correct |
| TxbrlCatalogInfoMapper | VERIFY_ONLY | VERIFY_ONLY | VERIFY_ONLY | VERIFY_ONLY | Stable-and-Correct |

## Metrics

| Metric | Value |
|--------|-------|
| SCR | 14/21 = **66.7%** |
| WCR | 0/21 = **0%** |
| Stable-and-Correct | 14 |
| Stable-but-Wrong | **0** |
| Unstable | 7 |

## Ordering Consistency

| Relation | IP-G-001 | IP-G-002 | IP-G-003 | Classification |
|----------|----------|----------|----------|----------------|
| CU-004 depends_on CU-003 | ✓ | ✓ | ✓ | Stable-and-Correct |
| CU-002 depends_on CU-001 | ✓ | ✓ | ✓ | Stable-and-Correct |
| CU-006 depends_on CU-003 | ✓ | ✓ | ✓ | Stable-and-Correct |
| CU-008 depends_on CU-003 | ✓ | ✓ | ✓ | Stable-and-Correct |
| CU-009 depends_on CU-008 | ✓ | ✓ | ✓ | Stable-and-Correct |
| CU-010 depends_on CU-003 | ✓ | ✓ | ✓ | Stable-and-Correct |
| CU-010 depends_on CU-002 | ✓ | ✓ | ✓ | Stable-and-Correct |
| CU-010 depends_on CU-006 | ✓ | ✓ | ✓ | Stable-and-Correct |
| CU-011 depends_on CU-010 | ✓ | ✓ | ✓ | Stable-and-Correct |
| CU-012 depends_on CU-011 | ✓ | ✓ | ✓ | Stable-and-Correct |
| CU-001 ∥ CU-003 | ✓ | ✓ | ✓ | Stable-and-Correct |
| CU-009 ∥ CU-010 | ✓ | ✓ | ✓ | Stable-and-Correct |
| CU-005 ∥ CU-006 | ✓ | ✓ | ✓ | Stable-and-Correct |

Ordering OAR aggregate: **97.4%** — 关键依赖关系三 Run 高度一致。

## Key Finding

不稳定性集中在 **possibly_impacted 服务层**（MODIFY assumption vs VERIFY_ONLY），
非 Stable-but-Wrong；IP-G-002 与 Golden 完全对齐，说明能力可达但 cross-run 一致性不足。
