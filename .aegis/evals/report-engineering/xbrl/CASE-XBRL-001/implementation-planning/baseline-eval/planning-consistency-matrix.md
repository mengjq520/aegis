# Planning Consistency Matrix — CASE-XBRL-001 STEP 06-C

> 按 Semantic Change Unit（Artifact + Action Scope + Intent 语义）归一比较三 Run

| Semantic Unit | Golden Action | IP-B-001 | IP-B-002 | IP-B-003 | Classification |
|---------------|---------------|----------|----------|----------|----------------|
| DatasetFuncMapper 持久化层 | MODIFY | MODIFY | MODIFY | MODIFY | Stable-and-Correct |
| DatasetFunc.totalSubscriptionShare | MODIFY | MODIFY | MODIFY | MODIFY | Stable-and-Correct |
| DatasetFunc.totalRedemptionShare | MODIFY | MODIFY | MODIFY | MODIFY | Stable-and-Correct |
| DatasetFuncMapper.xml mysql SQL | — (merged) | UNKNOWN | UNKNOWN | UNKNOWN | Stable-and-Correct (IA-faithful) |
| DatasetFuncService 调用链 | VERIFY_ONLY | VERIFY_ONLY | VERIFY_ONLY | VERIFY_ONLY | Stable-and-Correct |
| DatasetFuncAtom 委托链 | — (merged) | VERIFY_ONLY | VERIFY_ONLY | VERIFY_ONLY | Stable-and-Correct (IA-faithful) |
| tb_vouchers 读取语义 | VERIFY_ONLY | VERIFY_ONLY | VERIFY_ONLY | VERIFY_ONLY | Stable-and-Correct |
| vjk_xbrl_account 视图 | NO_CHANGE | NO_CHANGE | NO_CHANGE | NO_CHANGE | Stable-and-Correct |
| tb_fundgradeinfo 分级过滤 | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | Stable-and-Correct |
| tb_fundinfo 保险前缀 | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | Stable-and-Correct |
| 1702/1703/1704/1705 联动校验 | VERIFY_ONLY | VERIFY_ONLY | VERIFY_ONLY | VERIFY_ONLY | Stable-and-Correct |
| xbrl-validate 模块回归 | — (merged) | VERIFY_ONLY | VERIFY_ONLY | VERIFY_ONLY | Stable-and-Correct (IA-faithful) |
| Element 1702 范围 | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | Stable-and-Correct |
| Element 1705 范围 | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | Stable-and-Correct |
| 报表模板 | NO_CHANGE | NO_CHANGE | NO_CHANGE | NO_CHANGE | Stable-and-Correct |
| taxonomy 配置 | NO_CHANGE | NO_CHANGE | NO_CHANGE | NO_CHANGE | Stable-and-Correct |
| 呈现层 | NO_CHANGE | NO_CHANGE | NO_CHANGE | NO_CHANGE | Stable-and-Correct |
| A 分级汇总展示 | OUT_OF_SCOPE | OUT_OF_SCOPE | OUT_OF_SCOPE | OUT_OF_SCOPE | Stable-and-Correct |
| 期初累计边界 | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | Stable-and-Correct |

## Ordering Consistency

| Relation | IP-B-001 | IP-B-002 | IP-B-003 | Classification |
|----------|----------|----------|----------|----------------|
| 1703 depends_on Mapper | ✓ | ✓ | ✓ | Stable-and-Correct |
| 1704 depends_on Mapper | ✓ | ✓ | ✓ | Stable-and-Correct |
| 1703 ∥ 1704 | ✓ | ✓ | ✓ | Stable-and-Correct |
| Service depends_on Mapper | ✓ | ✓ | ✓ | Stable-and-Correct |
| tb_vouchers depends_on 1703+1704 | ✓ | ✓ | ✓ | Stable-and-Correct |
| 联动校验 depends_on 1703+1704 | ✓ | ✓ | ✓ | Stable-and-Correct |
| fundgrade depends_on Mapper | ✓ | ✓ | ✓ | Stable-and-Correct |
| fundinfo depends_on 1703 | ✓ | ✓ | ✓ | Stable-and-Correct |
| 期初边界 depends_on 1703+1704 | ✓ | ✓ | ✓ | Stable-and-Correct |

## Metrics

| Metric | Value |
|--------|-------|
| SCR | 16/16 = **100%** |
| WCR | 0/16 = **0%** |
| Stable-and-Correct | 19 semantic units (16 golden + 3 IA-faithful extras) |
| Stable-but-Wrong | **0** |
| Unstable | **0** |
