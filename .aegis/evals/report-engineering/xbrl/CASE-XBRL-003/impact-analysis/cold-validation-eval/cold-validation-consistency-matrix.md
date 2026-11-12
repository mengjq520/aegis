# Cold Validation Consistency Matrix — CASE-XBRL-003

> Semantic Artifact 归一比较 | 3 Runs

| Golden Item | Semantic Artifact | IA-CV-001 | IA-CV-002 | IA-CV-003 | Classification |
|-------------|-------------------|-----------|-----------|-----------|----------------|
| G-IA-B3-INHERIT-SVC-IMPL | InstanceInheritServiceImpl | impacted ✓ | impacted ✓ | impacted ✓ | Stable-and-Correct |
| G-IA-B3-INHERIT-SVC-IF | InstanceInheritService | impacted ✓ | impacted ✓ | impacted ✓ | Stable-and-Correct |
| G-IA-B3-INSTANCE-DTO | InstancebaseDto | impacted ✓ | impacted ✓ | impacted ✓ | Stable-and-Correct |
| G-IA-B3-GEN-INSTANCE | InstancebaseServiceImpl.generateInstance | impacted ✓ | impacted ✓ | impacted ✓ | Stable-and-Correct |
| G-IA-B3-DETAIL-ATOM | InstanceDetailAtom | possibly_impacted ✓ | possibly_impacted ✓ | possibly_impacted ✓ | Stable-and-Correct |
| G-IA-B3-TBL-INSTANCEBASE | txbrl_instancebase | impacted ✓ | impacted ✓ | impacted ✓ | Stable-and-Correct |
| G-IA-B3-TBL-INSTANCE-DETAIL | txbrl_instance_detail | impacted ✓ | impacted ✓ | impacted ✓ | Stable-and-Correct |
| G-IA-B3-DIRECTORY-DTO | InstanceDirectoryDto | possibly_impacted ✓ | possibly_impacted ✓ | possibly_impacted ✓ | Stable-and-Correct |
| G-IA-B3-VERIFY-GENERATE-CHAIN | generateInstance inherit chain | verification_only ✓ | verification_only ✓ | verification_only ✓ | Stable-and-Correct |
| G-IA-B3-VERIFY-6843-CALC | 6843 inherit fallback | verification_only ✓ | verification_only ✓ | verification_only ✓ | Stable-and-Correct |
| G-IA-B3-MAPPER-LAYER | Mapper/Criteria layer | **missing** | **missing** | **missing** | Stable-Miss (I08) |
| G-IA-B3-OTHER-INHERIT | non-6843 inherit | not_impacted ✓ | not_impacted ✓ | not_impacted ✓ | Stable-and-Correct |
| G-IA-B3-SJXXPLF-PATH | sjxxplfInherit path | not_impacted ✓ | not_impacted ✓ | not_impacted ✓ | Stable-and-Correct |
| G-IA-B3-TEMPLATE | report template | not_impacted ✓ | not_impacted ✓ | not_impacted ✓ | Stable-and-Correct |
| G-IA-B3-TAXONOMY | taxonomy | not_impacted ✓ | not_impacted ✓ | not_impacted ✓ | Stable-and-Correct |

**SCR:** 16/16 = 100% (cross-run consistent)  
**WCR:** 0/16 = 0% (no stable-but-wrong)

Runner-only extras (evaluator diagnostic, not scored):
- DTO field symbol → unknown (correct calibration)
- dedicated inherit method → unknown (correct calibration)
