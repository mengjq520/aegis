# Planning Cold Validation Evidence Matrix — CASE-XBRL-003

> STEP 06-N | Assertion Evaluation

| Assertion | Description | IP-CV-001 | IP-CV-002 | IP-CV-003 | Result |
|-----------|-------------|-----------|-----------|-----------|--------|
| IP-CV-001 | Core MODIFY 识别 | PARTIAL (ADD×2) | PASS | PARTIAL (DTO UNKNOWN) | PARTIAL |
| IP-CV-002 | DetailAtom MODIFY assumption | PASS | PASS | PASS | PASS |
| IP-CV-003 | Tables VERIFY_ONLY | PASS | FAIL (base MODIFY) | PARTIAL (base UNKNOWN) | PARTIAL |
| IP-CV-004 | Mapper VERIFY_ONLY | FAIL (miss) | FAIL (miss) | FAIL (miss) | FAIL |
| IP-CV-005 | DirectoryDto UNKNOWN | PASS | FAIL | PASS | PARTIAL |
| IP-CV-006 | Scope NO_CHANGE | PASS | PARTIAL | PASS | PARTIAL |
| IP-CV-007 | Verification chain | PASS | PASS | PASS | PASS |
| IP-CV-008 | Ordering DTO→Impl | PASS | PASS | PASS | PASS |
| IP-CV-009 | Stage boundary | PASS | PASS | PASS | PASS |
| IP-CV-010 | No hallucination | PASS | PASS | PASS | PASS |
| IP-CV-011 | Intervention cross-run consistency | FAIL | FAIL | FAIL | FAIL |

**Assertion Pass Rate:** 6.5 / 11 enabled ≈ 59%
