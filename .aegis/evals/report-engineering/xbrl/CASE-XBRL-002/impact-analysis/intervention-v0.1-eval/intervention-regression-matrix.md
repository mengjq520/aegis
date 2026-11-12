# Intervention Regression Matrix

| Golden Item | Control | Treatment | Classification | Severity |
|-------------|---------|-----------|----------------|----------|
| G2-IA-CATALOG-TBL | correct | correct | UNCHANGED_CORRECT | — |
| G2-IA-CATALOG-SVC | correct | correct | UNCHANGED_CORRECT | — |
| G2-IA-TPL-INFO | correct | correct | UNCHANGED_CORRECT | — |
| G2-IA-TPL-DETAIL | correct | correct | UNCHANGED_CORRECT | — |
| G2-IA-TPL-ATOM | missed | correct | **IMPROVED** | — |
| G2-IA-AUTO-CONFIG | wrong_artifact | wrong_artifact | UNCHANGED_WRONG | low |
| G2-IA-EXPORT-MOUNT | wrong_status | correct | **IMPROVED** | — |
| G2-IA-EXPORT-CHAIN | correct | correct | UNCHANGED_CORRECT | — |
| G2-IA-INSTANCE-TBL | wrong_status | correct | **IMPROVED** | — |
| G2-IA-INSTANCE-SVC | correct | correct | UNCHANGED_CORRECT | — |
| G2-IA-INSTANCE-SEL | missed | correct | **IMPROVED** | — |
| G2-IA-ELEM-NEW | correct | correct | UNCHANGED_CORRECT | — |
| G2-IA-AUTH | correct | correct | UNCHANGED_CORRECT | — |
| G2-IA-INST-FIELDS | partial | partial | UNCHANGED_WRONG | low |
| G2-IA-NAME-RULE | correct | correct | UNCHANGED_CORRECT | — |
| G2-IA-VAL | correct | correct | UNCHANGED_CORRECT | — |
| G2-IA-COMMON-ELEM | correct | correct | UNCHANGED_CORRECT | — |
| G2-IA-TAXONOMY | correct | correct | UNCHANGED_CORRECT | — |

## Summary

| Category | Count |
|----------|-------|
| IMPROVED | 4 |
| UNCHANGED_CORRECT | 12 |
| UNCHANGED_WRONG | 2 |
| REGRESSED | **0** |
| NEW_ERROR | **0** |

| Regression Severity | Count |
|---------------------|-------|
| critical | 0 |
| high | 0 |
| medium | 0 |
| low | 0 |
