# v0.3 Research Priority Matrix

**Matrix ID:** IP-V03-PRIORITY-MATRIX-v1  
**Date:** 2026-09-21  
**Sorting principle:** Business value driven — not technology trend

---

## Scoring Legend (1–5)

| Dimension | 5 = highest priority impact |
|-----------|----------------------------|
| Business Value | Direct effect on real XBRL delivery quality |
| Frequency | How often observed in eval corpus + real tasks |
| Risk | Cost of wrong plan reaching implementation |
| Technical Difficulty | Effort to research/validate (5 = hardest) |
| Validation Feasibility | Can we design experiment with existing cases (5 = easiest) |

---

## Priority Ranking

| Rank | RQ / Gap | Business Value | Frequency | Risk | Tech Difficulty | Val. Feasibility | **Priority Score** |
|------|----------|----------------|-----------|------|-----------------|------------------|--------------------|
| 1 | RQ-V03-01 / GAP-001,002 (G05 Unknown Boundary) | 5 | 5 | 5 | 4 | 4 | **23** |
| 2 | RQ-V03-05 / GAP-007 (G02 Dependency) | 5 | 4 | 5 | 4 | 3 | **21** |
| 3 | RQ-V03-03 / GAP-005 (G03 ADD Generalization) | 4 | 4 | 4 | 3 | 4 | **19** |
| 4 | RQ-V03-06 / GAP-008 (G07 Large Decomposition) | 4 | 3 | 4 | 4 | 3 | **18** |
| 5 | RQ-V03-02 / GAP-003 (G06 Verification) | 4 | 3 | 3 | 2 | 5 | **17** |
| 6 | RQ-V03-04 / GAP-006 (G03 Cold Strategy) | 3 | 5 | 3 | 2 | 5 | **18** |
| 7 | RQ-V03-07 / GAP-004 (G01 Granularity) | 3 | 4 | 2 | 3 | 4 | **16** |
| 8 | RQ-V03-08 / GAP-010 (G10 Evaluation) | 3 | 4 | 3 | 3 | 4 | **17** |
| 9 | RQ-V03-09 / GAP-009 (G09 Knowledge) | 2 | 3 | 2 | 4 | 2 | **13** |
| 10 | RQ-V03-10 / GAP-011 (G08 Multi-Agent) | 2 | 2 | 3 | 5 | 2 | **14** |

**Priority Score** = Business Value + Frequency + Risk + Validation Feasibility − (Technical Difficulty − 3)

---

## Recommended Research Wave

### Wave 1 (Must address before v0.3 spec)

1. **Unknown Boundary Calibration (G05)** — stable-wrong 直接造成漏改/错改
2. **Dependency Propagation Framework (G02)** — inherit 类真实任务核心 pain

### Wave 2 (v0.3 spec scope candidates)

3. **ADD/CONFIGURE Task Branch (G03)** — 国泰君安类真实 ADD 需求
4. **Multi-Cold Validation Strategy (G03/G10)** — Release 成熟度
5. **Large Change Decomposition (G07)** — T202608312679-2 规模

### Wave 3 (Defer unless Wave 1–2 insufficient)

6. Knowledge Asset Layer (G09) — 业务价值低于边界校准
7. Multi-Agent Upstream Negotiation (G08) — 高难度、低近期可行性

---

## Explicitly Deprioritized

| Topic | Reason |
|-------|--------|
| Multi-Agent orchestration for its own sake | Technology trend; no direct eval evidence of delivery failure |
| Skill creation without gap closure | v0.1–v0.2 consistently NO_SKILL_NEEDED at baseline |
| v0.2 hotfix for CASE-003 residuals | Excluded by research boundary; requires v0.3 version |
