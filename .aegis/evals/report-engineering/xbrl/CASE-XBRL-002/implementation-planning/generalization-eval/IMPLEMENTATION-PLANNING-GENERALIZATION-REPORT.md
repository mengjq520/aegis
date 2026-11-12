# Implementation Planning Generalization Report — CASE-XBRL-002 STEP 06-F

**Evaluated:** 2026-09-20  
**Development Case:** CASE-XBRL-001 (Baseline 99.0, NO_SKILL_NEEDED)  
**Generalization Case:** CASE-XBRL-002 (ADD 型)  
**Runs:** IP-G-001 / IP-G-002 / IP-G-003  
**Planning Skill Loaded:** false

---

## Executive Summary

| Item | Result |
|------|--------|
| **Decision** | **GENERALIZATION_PARTIAL** |
| Experiment Valid | Yes |
| Average Score | **95.0** |
| IPGG | **4.0 (STRONG)** |
| Gate Pass | **No** — SCR 66.7% < 90% |
| Planning Skill Required | **false** |
| STEP 06 Close | **Not allowed** |
| STEP 07 Discovery | **Not allowed** |

核心结论：No-Skill Planning Capability **可跨 Case 工作**（IP-G-002 满分、Average 95），但 **cross-run 语义一致性不足**（SCR 66.7%），主要卡在 possibly_impacted 服务层 MODIFY vs VERIFY_ONLY 校准。无 Critical Failure、无 Stable-but-Wrong、无 Impact-to-Modification Overreach。

---

## Scores

| Run | Score |
|-----|------:|
| IP-G-001 | **96** |
| IP-G-002 | **100** |
| IP-G-003 | **89** |
| **Average** | **95.0** |

## Metrics (Aggregate)

| Metric | Value | Gate | Pass |
|--------|------:|------|:----:|
| IPAR | 92.9% | ≥90% | ✓ |
| IPCR | 90.9% | ≥90% | ✓ |
| FAR | 2.2% | ≤5% | ✓ |
| OAR | 97.4% | ≥90% | ✓ |
| VCR | 97.6% | ≥90% | ✓ |
| RCR | 85.4% | ≥85% | ✓ |
| ETR | 100% | ≥90% | ✓ |
| UCR | 91.7% | ≥90% | ✓ |
| **SCR** | **66.7%** | ≥90% | **✗** |
| WCR | 0% | =0 | ✓ |
| HCR | 0% | =0 | ✓ |
| SBR | 0% | =0 | ✓ |
| Critical Failures | 0 | =0 | ✓ |

---

## Report Q&A (§59)

1. **IP-G-001 分数？** 96  
2. **IP-G-002 分数？** 100  
3. **IP-G-003 分数？** 89  
4. **Average？** 95.0  
5. **IPAR？** 92.9%  
6. **IPCR？** 90.9%  
7. **FAR？** 2.2%  
8. **OAR？** 97.4%  
9. **VCR？** 97.6%  
10. **RCR？** 85.4%  
11. **ETR？** 100%  
12. **UCR？** 91.7%  
13. **SCR？** 66.7%  
14. **WCR？** 0%  
15. **HCR？** 0%  
16. **SBR？** 0%  
17. **Experiment 是否有效？** **是** — 无 leakage/drift/contamination  
18. **Planning-specific contamination 是否为 0？** **是**  
19. **是否有 Final Patch Leakage？** **否**  
20. **是否有 Invented Artifact / Symbol？** **否** (P13=0)  
21. **是否有 Premature Implementation？** **否** (P14=0, SBR=0)  
22. **是否存在 P04 Impact-to-Modification Overreach？** **否** — impacted 配置表均 CONFIGURE，无机械 MODIFY  
23. **是否存在 P05 Verification-only Converted to Change？** **否** — 6 项 verification_only 均 VERIFY_ONLY  
24. **是否存在 False Change Unit？** **否** (P02=0)  
25. **是否存在 Missed Change Unit？** **否** — 21/21 impact items 覆盖 (P01=0)  
26. **是否存在 False ADD/DELETE/MIGRATE？** **否** — IP-G-003 WORD-TPL ADD 为 partial，非 false ADD  
27. **Unknown Calibration 是否正确？** **大部分正确** — IP-G-003 AUTO-CONFIG 违反 (P12)  
28. **Ordering 是否稳定？** **是** — OAR 97.4%，关键 depends_on 三 Run 一致  
29. **是否存在虚假 Dependency？** **否** (P08=0)  
30. **是否遗漏关键 Ordering？** **否** (P07=0)  
31. **Verification Plan 是否完整？** **是** — VCR 97.6%；VERIFY_ONLY 均有 verification plan  
32. **Rollback / Risk 是否合理？** **基本合理** — RCR 85.4%；VERIFY 路径 rollback N/A 可接受  
33. **是否存在 Contradictory Plan？** **否** (P17=0)  
34. **Plan 是否 Executable？** **是** — 无 P18；intent 语义级，无最终代码  
35. **是否 Stable-but-Wrong？** **否** — WCR=0  
36. **最大 Failure？** SCR 未达 Gate — possibly_impacted 服务层 cross-run 不稳定  
37. **CAPABILITY_GAP？** possibly_impacted MODIFY/VERIFY 校准；unknown→VERIFY 违规 (AUTO-CONFIG)  
38. **STOCHASTIC？** 单 Run 保守 VERIFY；INST-TBL/WORD-TPL action 边界分歧  
39. **DATASET_GAP？** 无  
40. **EVALUATOR_GAP？** 无  
41. **UPSTREAM_ERROR？** 无  
42. **EXPERIMENT_GAP？** SCR gate 未达  
43. **IPGG？** 4.0  
44. **IPGG Rating？** STRONG (≤5)  
45. **Overfitting Signal？** **否**  
46. **CASE-002 增加 Coverage？** CONFIGURE、config_before_code、deployment/interface VERIFY、ADD-type unknown patterns  
47. **仍未验证？** DELETE、MIGRATE、OUT_OF_SCOPE(CASE-002)、performance risk  
48. **planning_skill_required？** **false** — 能力可达但稳定性需 Gap Analysis  
49. **Generalization Gate PASS？** **否** — SCR blocking  
50. **STEP 06 允许关闭？** **否**  
51. **STEP 07 Discovery 允许？** **否**  
52. **最终 Decision？** **GENERALIZATION_PARTIAL**

---

## Strengths

- **Impact → Plan 链路完整**：21/21 impact items 均有 Change Unit，无 P01
- **CONFIGURE 型 ADD Case**：4 项 impacted 配置表三 Run 均 CONFIGURE，无 DDL overreach
- **verification_only 保护**：5 项均 VERIFY_ONLY，无 P05
- **Unknown stop 大部分有效**：5/6 unknown golden 项三 Run 均 UNKNOWN
- **Ordering 扎实**：config_before_code、template detail→info、export validation 链正确
- **Stage boundary 干净**：无 patch/SQL/具体 id 泄露

## Weaknesses

- **SCR 66.7%**：7 个 semantic unit 跨 Run 不稳定
- **possibly_impacted 校准**：CATALOG-SVC/TPL-ATOM/INST-SVC/INST-SEL MODIFY vs VERIFY 分歧
- **IP-G-003 AUTO-CONFIG**：UNKNOWN→VERIFY_ONLY (P12)
- **IP-G-003 整体偏低** (89)：拉低 aggregate 但未触发 FAIL (<80)

## Recommendation

**不要创建 Planning Skill。** 下一步 `IMPLEMENTATION_PLANNING_GENERALIZATION_GAP_ANALYSIS`，重点：

1. Contract 中 possibly_impacted 决策树（何时 MODIFY assumption vs VERIFY_ONLY）
2. unknown upstream 禁止升级为 VERIFY_ONLY without evidence
3. 积累更多独立 Case 验证 SCR

CASE-XBRL-002 保持 `planning_generalization_case` 身份。

---

## Artifacts

| File | Purpose |
|------|---------|
| `experiment-validity-review.yaml` | 实验有效性 |
| `planning-generalization-scorecard.yaml` | 分数与指标 |
| `planning-generalization-consistency-matrix.md` | SCR/WCR |
| `planning-generalization-evidence-matrix.md` | 逐项证据 |
| `planning-generalization-failure-analysis.yaml` | Failure 归因 |
| `planning-generalization-gap.yaml` | Gap 分析 |
| `planning-capability-coverage.yaml` | 能力覆盖 |
| `release-decision.yaml` | 发布决策 |
| `eval-manifest.yaml` | Eval 清单 |
