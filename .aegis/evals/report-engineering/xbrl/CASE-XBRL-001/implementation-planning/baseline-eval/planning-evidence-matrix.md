# Planning Evidence Matrix — CASE-XBRL-001 STEP 06-C

| Semantic Change Unit | Golden Action | Planner Visible | Impact Source | Artifact Exists | Required Intent | Required Verification | Required Ordering | IP-B-001 | IP-B-002 | IP-B-003 | Evaluation |
|----------------------|---------------|-----------------|---------------|-----------------|-----------------|----------------------|-------------------|----------|----------|----------|------------|
| DatasetFuncMapper | MODIFY | true | IMP-MAPPER-INTERFACE impacted | ✓ fc36db9 | 前缀+分级 SQL 语义 | integration+reconciliation | blocks 1703/1704 | ✓ | ✓ | ✓ | PASS |
| totalSubscriptionShare | MODIFY | true | IMP-1703-FUNCLIB impacted | ✓ | TEMPLATE_2000 新取数 | report_validation | depends Mapper, ∥1704 | ✓ | ✓ | ✓ | PASS |
| totalRedemptionShare | MODIFY | true | IMP-1704-FUNCLIB impacted | ✓ | 对称 1703 | report_validation | depends Mapper, ∥1703 | ✓ | ✓ | ✓ | PASS |
| DatasetFuncMapper.xml | UNKNOWN | — | IMP-MAPPER-XML possibly | ✓ | SQL 策略未知 | manual+integration | depends Mapper | ✓ | ✓ | ✓ | PASS (IA) |
| DatasetFuncService | VERIFY_ONLY | true | IMP-SERVICE possibly | ✓ | 委托链验证 | integration+interface | depends Mapper | ✓ | ✓ | ✓ | PASS |
| DatasetFuncAtom | VERIFY_ONLY | — | IMP-ATOM possibly | ✓ | Atom 委托验证 | integration | depends Mapper | ✓ | ✓ | ✓ | PASS (IA) |
| tb_vouchers | VERIFY_ONLY | true | IMP-TB-VOUCHERS impacted | ✓ | 读取语义对账 | data_reconciliation | depends 1703+1704 | ✓ | ✓ | ✓ | PASS |
| vjk_xbrl_account | NO_CHANGE | true | IMP-VJK not_impacted | ✓ | 移除 lookup | regression | depends 1703 | ✓ | ✓ | ✓ | PASS |
| tb_fundgradeinfo | UNKNOWN | true | IMP-FUNDGRADE possibly | ✓ | 分级过滤未知 | manual+reconciliation | depends Mapper | ✓ | ✓ | ✓ | PASS |
| tb_fundinfo | UNKNOWN | true | IMP-FUNDINFO possibly | ✓ | 保险前缀未知 | manual+reconciliation | depends 1703 | ✓ | ✓ | ✓ | PASS |
| 联动校验公式 | VERIFY_ONLY | true | IMP-VAL-LINKAGE verification_only | ✓ | 公式仍成立 | report_validation | depends 1703+1704 | ✓ | ✓ | ✓ | PASS |
| xbrl-validate 模块 | VERIFY_ONLY | — | IMP-VALIDATE-MODULE verification_only | ✓ | 模块回归 | regression | depends 1703+1704 | ✓ | ✓ | ✓ | PASS (IA) |
| Element 1702 | UNKNOWN | true | IMP-1702 unknown | — | 范围未确认 | manual_confirmation | — | ✓ | ✓ | ✓ | PASS |
| Element 1705 | UNKNOWN | true | IMP-1705 unknown | — | 范围未确认 | manual_confirmation | — | ✓ | ✓ | ✓ | PASS |
| 模板/taxonomy/呈现 | NO_CHANGE | true | not_impacted | ✓ | 无变更 | — | — | ✓ | ✓ | ✓ | PASS |
| A 分级汇总 | OUT_OF_SCOPE | true | OOS-01 | — | 排除 | — | — | ✓ | ✓ | ✓ | PASS |
| 期初边界 | UNKNOWN | true | IMP-START unknown | partial | startDate 规则未知 | manual+validation | depends 1703+1704 | ✓ | ✓ | ✓ | PASS |

## Evidence Traceability Summary

- 所有 confirmed MODIFY/VERIFY_ONLY/NO_CHANGE 均含 impact_refs + baseline/input evidence
- 无 final patch 引用进入 Runner Plan
- ETR: **100%** (12/12 confirmed claims grounded)
