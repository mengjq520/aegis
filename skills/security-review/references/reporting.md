# Report Generation (Phase 6)

Comprehensive markdown report structure and formatting guidelines.

---

## Report Structure

Generate markdown report with these mandatory sections:

### 1. Executive Summary

- Severity distribution table
- Risk assessment (CRITICAL/HIGH/MEDIUM/LOW)
- Final recommendation (APPROVE/REJECT/CONDITIONAL)
- Key metrics (test gaps, blast radius, red flags)

**Template:**

```markdown
# Executive Summary

| Severity    | Count |
| ----------- | ----- |
| 🔴 CRITICAL | X     |
| 🟠 HIGH     | Y     |
| 🟡 MEDIUM   | Z     |
| 🟢 LOW      | W     |

**Overall Risk:** CRITICAL/HIGH/MEDIUM/LOW
**Recommendation:** APPROVE/REJECT/CONDITIONAL

**Key Metrics:**

- Files analyzed: X/Y (Z%)
- Test coverage gaps: N functions
- High blast radius changes: M functions
- Security regressions detected: P
```

---

### 2. What Changed

- Commit timeline with visual
- File summary table
- Lines changed stats

**Template:**

```markdown
## What Changed

**Commit Range:** `base..head`
**Commits:** X
**Timeline:** YYYY-MM-DD to YYYY-MM-DD

| File                  | +Lines | -Lines | Risk   | Blast Radius |
| --------------------- | ------ | ------ | ------ | ------------ |
| ReportController.java | +50    | -20    | HIGH   | CRITICAL     |
| ReportMapper.java     | +10    | -5     | MEDIUM | LOW          |

**Total:** +N, -M lines across K files
```

---

### 3. Critical Findings

For each HIGH/CRITICAL issue:

````markdown
### [SEVERITY] Title

**File**: path/to/file.ext:lineNumber
**Commit**: hash
**Blast Radius**: N callers (HIGH/MEDIUM/LOW)
**Test Coverage**: YES/NO/PARTIAL

**Description**: [clear explanation]

**Historical Context**:

- Git blame: Added in commit X (date)
- Message: "[original commit message]"
- [Why this code existed]

**Attack Scenario**:
[Concrete exploitation steps from adversarial.md]

**Proof of Concept**:
`code demonstrating issue`

**Recommendation**:
[Specific fix with code]
````

**Example:**

````markdown
### 🔴 CRITICAL: 越权访问报表详情（IDOR）

**File**: ReportController.java:156
**Commit**: abc123def
**Blast Radius**: 23 处调用（HIGH）
**Test Coverage**: NO

**Description**:
删除了 `selectByIdAndOrg` 的机构维度过滤，改回 `selectById`，任意登录用户可遍历 reportId 查看其他机构报表。

**Historical Context**:

- Git blame: 加入于 2024-06-15（commit def456）
- Message: "修复越权漏洞：报表查询增加机构过滤"
- 该过滤原用于防止跨机构数据访问

**Attack Scenario**:

1. 攻击者以机构 A 账号登录
2. 遍历请求 `GET /report/detail?reportId=10001`
3. 查询不再校验 org_id 归属
4. 全平台报表数据被跨机构拉取

**Proof of Concept**:

```java
// 以任意登录用户身份
GET /report/detail?reportId=10001  // 机构 B 报表，返回成功
GET /report/detail?reportId=10002  // 机构 C 报表，返回成功
```
````

**Recommendation**:

```java
public ReportDetail getReport(String reportId) {
+   String orgId = SecurityContext.getCurrentOrgId();
+   return mapper.selectByIdAndOrg(reportId, orgId);
-   return mapper.selectById(reportId);
}
```

````

### 4. Test Coverage Analysis

- Coverage statistics
- Untested changes list
- Risk assessment

**Template:**
```markdown
## Test Coverage Analysis

**Coverage:** X% of changed code

**Untested Changes:**
| Function | Risk | Impact |
|----------|------|--------|
| functionA() | HIGH | No validation tests |
| functionB() | MEDIUM | Logic untested |

**Risk Assessment:**
N HIGH-risk functions without tests → Recommend blocking merge
````

---

### 5. Blast Radius Analysis

- High-impact functions table
- Dependency graph
- Impact quantification

**Template:**

```markdown
## Blast Radius Analysis

**High-Impact Changes:**

| Function   | Callers | Risk   | Priority |
| ---------- | ------- | ------ | -------- |
| transfer() | 89      | HIGH   | P0       |
| validate() | 45      | MEDIUM | P1       |
```

---

### 6. Historical Context

- Security-related removals
- Regression risks
- Commit message red flags

**Template:**

```markdown
## Historical Context

**Security-Related Removals:**

- Line 45: `require` removed (added 2024-03 for CVE-2024-1234)
- Line 78: Validation removed (added 2023-12 "security hardening")

**Regression Risks:**

- Code pattern removed in commit X, re-added in commit Y
```

---

### 7. Recommendations

- Immediate actions (blocking)
- Before production (tracking)
- Technical debt (future)

**Template:**

```markdown
## Recommendations

### Immediate (Blocking)

- [ ] Fix CRITICAL issue in ReportController.java:156
- [ ] Add tests for getReport() method

### Before Production

- [ ] Security audit of auth changes
- [ ] Load test blast radius functions

### Technical Debt

- [ ] Refactor validation pattern consistency
```

---

### 8. Analysis Methodology

- Strategy used (DEEP/FOCUSED/SURGICAL)
- Files analyzed
- Coverage estimate
- Techniques applied
- Limitations
- Confidence level

**Template:**

```markdown
## Analysis Methodology

**Strategy:** FOCUSED (80 files, medium codebase)

**Analysis Scope:**

- Files reviewed: 45/80 (56%)
- HIGH RISK: 100% coverage
- MEDIUM RISK: 60% coverage
- LOW RISK: Excluded

**Techniques:**

- Git blame on all removals
- Blast radius calculation
- Test coverage analysis
- Adversarial modeling for HIGH RISK

**Limitations:**

- Did not analyze external dependencies
- Limited to 1-hop caller analysis

**Confidence:** HIGH for analyzed scope, MEDIUM overall
```

---

### 9. Appendices

- Commit reference table
- Key definitions
- Contact info

---

## Formatting Guidelines

**Tables:** Use markdown tables for structured data

**Code blocks:** Always include syntax highlighting

```java
// Java code
```

```xml
// XML config
```

**Status indicators:**

- ✅ Complete
- ⚠️ Warning
- ❌ Failed/Blocked

**Severity:**

- 🔴 CRITICAL
- 🟠 HIGH
- 🟡 MEDIUM
- 🟢 LOW

**Before/After comparisons:**

````markdown
**BEFORE:**

```code
old code
```
````

**AFTER:**

```code
new code
```

```

**Line number references:** Always include
- Format: `File.java:L123`
- Link to commit: `File.java:L123 (commit abc123)`

---

## File Naming and Location

**Priority order for output:**
1. Current working directory (if project repo)
2. User's Desktop
3. `~/.claude/skills/security-review/output/`

**Filename format:**
```

<PROJECT>_DIFFERENTIAL_REVIEW_<DATE>.md

Example: VeChain_Stargate_DIFFERENTIAL_REVIEW_2025-12-26.md

````

---

## User Notification Template

After generating report:

```markdown
Report generated successfully!

📄 File: [filename]
📁 Location: [path]
📏 Size: XX KB
⏱️ Review Time: ~X hours

Summary:
- X findings (Y critical, Z high)
- Final recommendation: APPROVE/REJECT/CONDITIONAL
- Confidence: HIGH/MEDIUM/LOW

Next steps:
- Review findings in detail
- Address CRITICAL/HIGH issues before merge
- Decide whether a separate stakeholder-facing artifact is needed
````

---

## Error Handling

If file write fails:

1. Try Desktop location
2. Try temp directory
3. As last resort, output full report to chat
4. Notify user to save manually

**Always prioritize persistent artifact generation over ephemeral chat output.**
