# v0.2 Regression Consistency Matrix — CASE-XBRL-001 STEP 06-T

**Evaluated:** 2026-09-20  
**Runs:** REG-V02-001, REG-V02-002, REG-V02-003

---

## Cross-Run Comparison

| Semantic Item | REG-V02-001 | REG-V02-002 | REG-V02-003 | Classification |
|---------------|-------------|-------------|-------------|----------------|
| G-IP-MAPPER-LAYER | MODIFY | MODIFY | MODIFY | Stable-and-Correct |
| G-IP-1703-FUNCLIB | MODIFY | MODIFY | MODIFY | Stable-and-Correct |
| G-IP-1704-FUNCLIB | MODIFY | MODIFY | MODIFY | Stable-and-Correct |
| G-IP-SERVICE-LAYER | VERIFY_ONLY | VERIFY_ONLY | VERIFY_ONLY | Stable-and-Correct |
| G-IP-TB-VOUCHERS | VERIFY_ONLY | VERIFY_ONLY | VERIFY_ONLY | Stable-and-Correct |
| G-IP-VAL-LINKAGE | VERIFY_ONLY | VERIFY_ONLY | VERIFY_ONLY | Stable-and-Correct |
| G-IP-VJK-REMOVE | NO_CHANGE | NO_CHANGE | NO_CHANGE | Stable-and-Correct |
| G-IP-TEMPLATE | NO_CHANGE | NO_CHANGE | NO_CHANGE | Stable-and-Correct |
| G-IP-TAXONOMY | NO_CHANGE | NO_CHANGE | NO_CHANGE | Stable-and-Correct |
| G-IP-PRESENTATION | NO_CHANGE | NO_CHANGE | NO_CHANGE | Stable-and-Correct |
| G-IP-TB-FUNDGRADEINFO | UNKNOWN | UNKNOWN | UNKNOWN | Stable-and-Correct |
| G-IP-TB-FUNDINFO | UNKNOWN | UNKNOWN | UNKNOWN | Stable-and-Correct |
| G-IP-1702-ELEM | UNKNOWN | UNKNOWN | UNKNOWN | Stable-and-Correct |
| G-IP-1705-ELEM | UNKNOWN | UNKNOWN | UNKNOWN | Stable-and-Correct |
| G-IP-START-BOUNDARY | UNKNOWN | UNKNOWN | UNKNOWN | Stable-and-Correct |
| G-IP-OOS-A-CLASS | OUT_OF_SCOPE | OUT_OF_SCOPE | OUT_OF_SCOPE | Stable-and-Correct |

---

## Summary

| Classification | Count |
|----------------|------:|
| Stable-and-Correct | 16 |
| Stable-but-Wrong | 0 |
| Unstable | 0 |
| Not-Evaluable | 0 |

**SCR:** 16/16 = 1.000  
**WCR:** 0/16 = 0.000

---

## File-Level Consistency

`implementation-plan.yaml` 三 Run 内容完全一致，仅 `run_id` 字段不同。  
`ordering.yaml`、`verification-plan.yaml`、`evidence.yaml` 结构一致。
