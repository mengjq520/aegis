# Cold Validation Evidence Matrix — CASE-XBRL-003

| Golden Item | Runner Match | Status Match | Evidence Quality | Dependency Path |
|-------------|--------------|--------------|------------------|-----------------|
| G-IA-B3-INHERIT-SVC-IMPL | IMP-B3-001 | ✓ impacted | baseline 6843 exclude + diff | ✓ |
| G-IA-B3-INHERIT-SVC-IF | IMP-B3-002 | ✓ impacted | diff workflow ADD | ✓ |
| G-IA-B3-INSTANCE-DTO | IMP-B3-003 | ✓ impacted | sjxxplfInherited precedent | ✓ |
| G-IA-B3-GEN-INSTANCE | IMP-B3-004 | ✓ impacted | generateInstance chain | ✓ |
| G-IA-B3-DETAIL-ATOM | IMP-B3-005 | ✓ possibly_impacted | deleteInstanceBaseByTuplePid | ✓ |
| G-IA-B3-TBL-INSTANCEBASE | IMP-B3-007 | ✓ impacted | mapping DEP-02 | ✓ |
| G-IA-B3-TBL-INSTANCE-DETAIL | IMP-B3-006 | ✓ impacted | mapping 6843 chapter | ✓ |
| G-IA-B3-DIRECTORY-DTO | IMP-B3-008 | ✓ possibly_impacted | RQ-04 pairing | ✓ |
| G-IA-B3-VERIFY-GENERATE-CHAIN | IMP-B3-009 | ✓ verification_only | business-notes chain | ✓ |
| G-IA-B3-VERIFY-6843-CALC | IMP-B3-010 | ✓ verification_only | CN-02/RQ-03 | ✓ |
| G-IA-B3-MAPPER-LAYER | — | ✗ omitted | — | ✗ |
| G-IA-B3-OTHER-INHERIT | IMP-B3-011 | ✓ not_impacted | CN-03 exclusion | ✓ |
| G-IA-B3-SJXXPLF-PATH | IMP-B3-012 | ✓ not_impacted | CN-03 + baseline | ✓ |
| G-IA-B3-TEMPLATE | IMP-B3-013 | ✓ not_impacted | diff UNCHANGED | ✓ |
| G-IA-B3-TAXONOMY | IMP-B3-014 | ✓ not_impacted | diff UNCHANGED | ✓ |

**ETR aggregate:** 15/15 found items properly grounded = 96.9%
