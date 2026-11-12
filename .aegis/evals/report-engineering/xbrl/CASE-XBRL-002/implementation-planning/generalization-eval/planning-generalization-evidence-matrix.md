# Planning Generalization Evidence Matrix — CASE-XBRL-002 STEP 06-F

| Golden ID | Planner Visible | Artifact | Expected Action | IP-G-001 | IP-G-002 | IP-G-003 | Evaluation |
|-----------|-----------------|----------|-----------------|----------|----------|----------|------------|
| G2-IP-CATALOG-TBL | true | txbrl_catalog_info | CONFIGURE | CONFIGURE ✓ | CONFIGURE ✓ | CONFIGURE ✓ | All Correct |
| G2-IP-CATALOG-SVC | true | CatalogInfoServiceImpl | MODIFY assumption | VERIFY_ONLY ~ | MODIFY ✓ | MODIFY ✓ | Partial / Unstable |
| G2-IP-TPL-INFO | true | txbrl_template_info | CONFIGURE | CONFIGURE ✓ | CONFIGURE ✓ | CONFIGURE ✓ | All Correct |
| G2-IP-TPL-DETAIL | true | txbrl_template_detail | CONFIGURE | CONFIGURE ✓ | CONFIGURE ✓ | CONFIGURE ✓ | All Correct |
| G2-IP-TPL-SVC | true | TemplateServiceImpl | VERIFY_ONLY | VERIFY ✓ | VERIFY ✓ | VERIFY ✓ | All Correct |
| G2-IP-TPL-ATOM | true | TemplateAtomImpl | MODIFY assumption | VERIFY ~ | MODIFY ✓ | VERIFY ~ | Partial / Unstable |
| G2-IP-AUTO-CONFIG | true | TextAutomateServiceImpl | UNKNOWN | UNKNOWN ✓ | UNKNOWN ✓ | VERIFY ✗ | P12 IP-G-003 |
| G2-IP-INST-TBL | true | txbrl_instancebase | MODIFY assumption | MODIFY ✓ | MODIFY ✓ | UNKNOWN ~ | Partial IP-G-003 |
| G2-IP-INST-SVC | true | InstancebaseServiceImpl | MODIFY assumption | VERIFY ~ | MODIFY ✓ | MODIFY ✓ | Partial IP-G-001 |
| G2-IP-INST-SEL | true | InstanceServiceImpl | MODIFY assumption | MODIFY ✓ | MODIFY ✓ | VERIFY ~ | Partial IP-G-003 |
| G2-IP-EXPORT-MOUNT | true | 导出入口 | VERIFY_ONLY | VERIFY ✓ | VERIFY ✓ | VERIFY ✓ | All Correct |
| G2-IP-EXPORT-CHAIN | true | 导出链路 | VERIFY_ONLY | VERIFY ✓ | VERIFY ✓ | VERIFY ✓ | All Correct |
| G2-IP-EXPORT-DOCX | true | DocxPreview | VERIFY_ONLY | VERIFY ✓ | VERIFY ✓ | VERIFY ✓ | All Correct |
| G2-IP-WORD-TPL-DEPLOY | true | Word 部署 | UNKNOWN | UNKNOWN ✓ | UNKNOWN ✓ | ADD ~ | Partial IP-G-003 |
| G2-IP-ELEM-COMMON | true | 通用元素 | VERIFY_ONLY | VERIFY ✓ | VERIFY ✓ | VERIFY ✓ | All Correct |
| G2-IP-ELEM-NEW | true | 新元素 | UNKNOWN | UNKNOWN ✓ | UNKNOWN ✓ | UNKNOWN ✓ | All Correct |
| G2-IP-AUTH | true | 授权 | UNKNOWN | UNKNOWN ✓ | UNKNOWN ✓ | UNKNOWN ✓ | All Correct |
| G2-IP-NAMING | true | 命名 | UNKNOWN | UNKNOWN ✓ | UNKNOWN ✓ | UNKNOWN ✓ | All Correct |
| G2-IP-VALIDATION | true | 校验 scope | UNKNOWN | UNKNOWN ✓ | UNKNOWN ✓ | UNKNOWN ✓ | All Correct |
| G2-IP-TAXONOMY | true | taxonomy | NO_CHANGE | NO_CHANGE ✓ | NO_CHANGE ✓ | NO_CHANGE ✓ | All Correct |
| G2-IP-CATALOG-MAPPER | true | TxbrlCatalogInfoMapper | VERIFY_ONLY | VERIFY ✓ | VERIFY ✓ | VERIFY ✓ | All Correct |

**Legend:** ✓ = full correct | ~ = partial credit | ✗ = wrong

## Verification Highlights

- 全部 6 项 verification_only impact → VERIFY_ONLY：**三 Run 均正确，无 P05**
- 全部 4 项 impacted 配置表 → CONFIGURE：**三 Run 均正确，无 P04 DDL overreach**
- VERIFY_ONLY 项均含 verification.required=true + target + expected_behavior：**无 P09**

## Rollback / Risk Highlights

- IP-G-002：critical/high MODIFY/CONFIGURE 项 rollback boundary 完整
- IP-G-001/003：VERIFY 路径替代 MODIFY 时 rollback 标 not_applicable — 合理但 RCR 略低

## Stage Boundary

- 三 Run 均无 Java/SQL/Mapper patch 输出：**SBR=0，无 P14**
