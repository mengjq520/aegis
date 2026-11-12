# Implementation Planning Cold Gap Analysis Report — CASE-XBRL-003

> STEP 06-O | Source: COLD_VALIDATION_PARTIAL (avg 83.33)

## Executive Summary

CASE-XBRL-003 Independent Cold Validation 得到 **COLD_VALIDATION_PARTIAL**。实验有效；**无 Critical Failure / WCR / Hallucination**。Intervention v0.1 在核心 inherit 链上泛化成功，但 **Frozen Gate 五项未达标**（Average、IPAR、IPCR、FAR、SCR）。

**Primary Decision:** `CAPABILITY_FIX_REQUIRED`  
**Next:** `SPEC_IMPLEMENTATION_PLANNING_INTERVENTION_V02`  
**STEP 06:** 仍 OPEN · **STEP 07:** 禁止

---

## 1. 为什么是 PARTIAL？

| 维度 | 结果 |
|------|------|
| Average | **83.33** ✗ (< 90) |
| IP-CV-001 | 85.0 |
| IP-CV-002 | 81.0 |
| IP-CV-003 | 84.0 |
| Critical Failures | 0 |
| WCR / HCR / SBR | 0 |

**Blocking metrics:** IPAR 78.1% · IPCR 83.3% · FAR 14.3% max · **SCR 56.3%**

---

## 2. 根因分类

### 系统性（三 Run 一致）— 高优先级

| Gap | Taxonomy | Golden | 说明 |
|-----|----------|--------|------|
| **GC-CV-01** | P01 | G-IP-B3-MAPPER-LAYER | Mapper VERIFY_ONLY companion sweep 100% 遗漏 |
| **GC-CV-02** | P01 | G-IP-B3-GRADE-PAIRING | RQ-04 配对验证未独立分解 |

→ **v0.1 缺 Verification Decomposition / Persistence Sweep 规则**

### 随机性 / 跨 Run — 中优先级

| Gap | Runs | 说明 |
|-----|------|------|
| GC-CV-03 | 001/002/003 | Interface ADD/MODIFY、DTO、DirectoryDto SCR 漂移 |
| GC-CV-04 | 002 | not_impacted → VERIFY_ONLY 误标 |

→ **v0.1 IP-R01/R02 部分有效但未完全收敛 SCR**

### 已排除

- Upstream Error · Evaluator Error · Dataset Gap · Stable-but-Wrong · Hallucination

---

## 3. Intervention v0.2 候选（仅 Spec）

| ID | 规则 | 优先级 |
|----|------|--------|
| **IC-CV-01** | IP-R03 Persistence Companion Sweep | HIGH |
| **IC-CV-02** | IP-R04 Requirement Verification Decomposition | HIGH |
| **IC-CV-03** | IP-R05 Interface/DirectoryDto 校准 + IP-R01 加强 | MEDIUM |
| IC-CV-04 | IP-R06 not_impacted Hard NO_CHANGE | LOW (optional) |

**Skill Required:** false · **Mechanism:** 延续 RULE 扩展

---

## 4. 生命周期影响

```
v0.1 Evidence Chain (保留):
  CASE-001 Regression PASS ✅
  CASE-002 Lift ACCEPTED ✅
  CASE-003 Cold PARTIAL ✅ (valid evidence for v0.1 limits)

v0.2 路径:
  SPEC v0.2 → Build → Regression(001) → Re-lift(002)
  → NEW Cold Case Selection (003 变 development_case)
  → New IP-CV → 目标 COLD_VALIDATION_PASS → STEP 06 CLOSE
```

**重要：** 不得因 PARTIAL 直接改 v0.1 或关闭 STEP 06。

---

## 5. 决策

| 项目 | 值 |
|------|-----|
| primary_decision | CAPABILITY_FIX_REQUIRED |
| intervention_v01 | insufficient_for_cold_pass |
| step_06_close | false |
| step_07_allowed | false |
| next_action | SPEC_IMPLEMENTATION_PLANNING_INTERVENTION_V02 |

---

## 产出索引

- `planning-cold-gap-decision.yaml`
- `planning-capability-gap-clusters.yaml`
- `planning-gap-failure-inventory.yaml`
- `planning-intervention-candidates.yaml`
- `planning-gap-coverage-analysis.yaml`
