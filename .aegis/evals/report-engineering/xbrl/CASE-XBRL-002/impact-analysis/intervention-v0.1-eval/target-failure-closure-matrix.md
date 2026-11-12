# Target Failure Closure Matrix

| intervention_id | source_gap | source_failure | Control Fail | Treatment Fail | Golden Items | Closure | Status |
|-----------------|------------|----------------|--------------|----------------|--------------|---------|--------|
| INT-001 | GAP-CAP-001 | F-G2-001 I01 | 3/3 runs | 0/3 | G2-IA-TPL-ATOM | 100% | **FIXED** |
| INT-002 | GAP-CAP-002 | F-G2-002 I01 | 3/3 | 0/3 | G2-IA-INSTANCE-SEL | 100% | **FIXED** |
| INT-003 | GAP-CAP-003 | F-G2-003 I04 | 3/3 | 0/3 | G2-IA-INSTANCE-TBL | 100% | **FIXED** |
| INT-004 | GAP-CAP-004 | F-G2-004 I04 | 3/3 | 0/3 | G2-IA-EXPORT-MOUNT | 100% | **FIXED** |

## Out of Intervention Scope (unchanged by design)

| Failure | Classification | Control | Treatment | Status |
|---------|----------------|---------|-----------|--------|
| F-G2-005 I03 | DATASET_GAP | 3/3 wrong_artifact | 3/3 wrong_artifact | **UNCHANGED** |
| F-G2-006 I06 | DATASET_GAP | 3/3 partial | 3/3 partial | **UNCHANGED** |

**Target Capability Closure Rate: 4/4 = 100%**
