# Planning Generalization Root Cause Matrix — CASE-XBRL-002 STEP 06-G

| Failure ID | Taxonomy | IP-G-001 | IP-G-002 | IP-G-003 | Stable | Input OK | Upstream OK | Golden OK | Evaluator OK | Coverage Tested | Classification | Intervention | Evidence |
|------------|----------|----------|----------|----------|--------|----------|-------------|-----------|--------------|-----------------|----------------|--------------|----------|
| P03-INV-CATALOG-SVC | P03 | partial | ✓ | ✓ | No | Yes | Yes | Yes* | Yes | Yes | CAPABILITY_GAP | IC-01 | possibly_impacted |
| P03-INV-TPL-ATOM | P03 | partial | ✓ | partial | No | Yes | Yes | Yes* | Yes | Yes | CAPABILITY_GAP | IC-01 | INT-001 |
| P03-INV-INST-SVC | P03 | partial | ✓ | ✓ | No | Yes | Yes | Yes* | Yes | Yes | CAPABILITY_GAP | IC-01 | INT-002 |
| P03-INV-INST-SEL | P03 | ✓ | ✓ | partial | No | Yes | Yes | Yes* | Yes | Yes | CAPABILITY_GAP | IC-01 | possibly_impacted |
| P03-INV-INST-TBL | P03 | ✓ | ✓ | partial | No | Partial | Yes | Yes | Yes | Yes | DATASET_GAP | — | E-UK-03 |
| P03-INV-WORD-TPL | P03 | ✓ | ✓ | partial | No | Yes | Yes | Yes | Yes | Yes | CAPABILITY_GAP | IC-02 | unknown filename |
| P12-INV-AUTO-CONFIG | P12 | ✓ | ✓ | ✗ | No | Yes | Yes | Yes | Yes | Yes | CAPABILITY_GAP | IC-02 | config unknown |
| GATE-SCR-BELOW | — | — | — | — | Yes | Yes | Yes | Yes | Yes | Yes | CAPABILITY_GAP | IC-01 | SCR 66.7% |
| META-RCR-MARGINAL | — | marginal | ✓ | marginal | No | Yes | Yes | Yes | Yes | Partial | COVERAGE_GAP | — | VERIFY rollback |

\* Golden Yes with ambiguity: MODIFY assumption 与 Contract-legal VERIFY_ONLY 均为 Planning Cutoff 合法答案；Golden 取「最佳 Planner」路径，非 Evaluator 错误。

## Stable-but-Wrong 专项

| Semantic Unit | Golden | 三 Run 一致错误？ | 分类 |
|---------------|--------|-------------------|------|
| (none) | — | — | WCR=0 |

## P04 / P05 专项

| Check | Count | Capability Gap? |
|-------|------:|-----------------|
| P04 Impact→MODIFY overreach | 0 | N/A — 无 overreach |
| P05 verification_only→MODIFY | 0 | N/A — 保护有效 |

## Ordering 专项 (P06/P07/P08)

| Check | Result | Classification |
|-------|--------|----------------|
| OAR aggregate | 97.4% | 非 Capability Gap |
| 调用链→虚假 depends_on | 未发现 | 非 Evaluator Gap |

## Golden 审计摘要

| 审计项 | 结果 |
|--------|------|
| planner_visible 使用未来 Patch | 否 — 6 项 correctly false |
| Ordering 来自历史实施顺序 | 否 — 有 dependency evidence |
| Verification 要求具体测试代码 | 否 |
| Rollback 过细 | 否 |
| possibly_impacted Golden MODIFY vs Contract VERIFY 张力 | 存在但 partial credit 已处理 — 非 EVALUATOR_GAP 主因 |

## Root Cause 汇总

| Class | Count | 驱动 PARTIAL？ |
|-------|------:|:-------------:|
| CAPABILITY_GAP | 7 | **是** |
| DATASET_GAP | 1 | 否（stochastic） |
| COVERAGE_GAP | 1 | 否 |
| EVALUATOR_GAP | 0 | 否 |
| UPSTREAM_ERROR | 0 | 否 |
| EXPERIMENT_GAP | 0 | 否 |
