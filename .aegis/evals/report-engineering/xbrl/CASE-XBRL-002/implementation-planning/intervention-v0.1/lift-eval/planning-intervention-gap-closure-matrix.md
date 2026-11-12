# Planning Intervention Gap Closure Matrix — CASE-XBRL-002 STEP 06-I

| Gap Cluster | Source Failures | Target Rule | Control Failures | Treatment Failures | Ctrl SbW | Treat SbW | Closure | Target Metric Δ | Regression |
|-------------|-----------------|-------------|-----------------:|-------------------:|:--------:|:---------:|:-------:|:----------------|:----------:|
| **GC-01** Action Calibration | P03×4, GATE-SCR | IP-R01 | 7 unstable P03 | **0** | 0 | 0 | **CLOSED** | SCR +33.3pp; IPAR +7.1pp; IPCR +9.1pp | None |
| **GC-04** Unknown Preservation | P12×1, P03 WORD-TPL | IP-R02 | 1 P12 + 1 ADD | **0** | 0 | 0 | **CLOSED** | UCR +8.3pp; FAR −2.2pp | None |

## Not In Scope (Correctly Excluded)

| Cluster | Reason | Intervention Impact |
|---------|--------|---------------------|
| GC-DATASET-01 | DATASET_GAP — no Rule | N/A |
| GC-COV-01 | COVERAGE_GAP — not_yet_validated | N/A |

## Closure Summary

| Status | Count |
|--------|------:|
| CLOSED | **2** |
| PARTIALLY_CLOSED | 0 |
| NOT_CLOSED | 0 |
| WORSENED | 0 |

## Evidence

- **GC-01:** Control SCR 66.7% (7 unstable units) → Treatment SCR **100%** (0 unstable). possibly_impacted 服务/Atom 层三 Run 稳定 MODIFY assumption 或正确 VERIFY_ONLY。
- **GC-04:** IP-G-003 P12 (AUTO-CONFIG UNKNOWN→VERIFY) 消除；WORD-TPL ADD assumption → UNKNOWN。
