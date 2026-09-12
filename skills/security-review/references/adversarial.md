# Adversarial Vulnerability Analysis (Phase 5)

Structured methodology for finding vulnerabilities through attacker modeling.

**When to use:** After completing deep context analysis (Phase 4), apply this to all HIGH RISK changes.

---

## 1. Define Specific Attacker Model

**WHO is the attacker?**
- Unauthenticated external user
- Authenticated regular user
- Malicious administrator
- Compromised service / third-party
- Insider with limited access

**WHAT access/privileges do they have?**
- Public API access only
- Authenticated user role
- Specific permissions/tokens
- Service / API call capabilities

**WHERE do they interact with the system?**
- Specific HTTP endpoints
- Service / DAO methods
- Message queue / RPC interfaces
- External APIs

---

## 2. Identify Concrete Attack Vectors

```
ENTRY POINT: [Exact function/endpoint attacker can access]

ATTACK SEQUENCE:
1. [Specific API call/transaction with parameters]
2. [How this reaches the vulnerable code]
3. [What happens in the vulnerable code]
4. [Impact achieved]

PROOF OF ACCESSIBILITY:
- Show the function is public/external
- Demonstrate attacker has required permissions
- Prove attack path exists through actual interfaces
```

---

## 3. Rate Realistic Exploitability

**EASY:** Exploitable via public APIs with no special privileges
- Single request/call
- Common user access level
- No complex conditions required

**MEDIUM:** Requires specific conditions or elevated privileges
- Multiple steps or timing requirements
- Elevated but obtainable privileges
- Specific system state needed

**HARD:** Requires privileged access or rare conditions
- Admin/owner privileges needed
- Rare edge case conditions
- Significant resources required

---

## 4. Build Complete Exploit Scenario

```
ATTACKER STARTING POSITION:
[What the attacker has at the beginning]

STEP-BY-STEP EXPLOITATION:
Step 1: [Concrete action through accessible interface]
  - Command: [Exact call/request]
  - Parameters: [Specific values]
  - Expected result: [What happens]

Step 2: [Next action]
  - Command: [Exact call/request]
  - Why this works: [Reference to code change]
  - System state change: [What changed]

Step 3: [Final impact]
  - Result: [Concrete harm achieved]
  - Evidence: [How to verify impact]

CONCRETE IMPACT:
[Specific, measurable impact - not "could cause issues"]
- Exact amount of funds drained
- Specific privileges escalated
- Particular data exposed
```

---

## 5. Cross-Reference with Baseline Context

From baseline analysis (see [methodology.md](methodology.md#pre-analysis-baseline-context-building)), check:
- Does this violate a system-wide invariant?
- Does this break a trust boundary?
- Does this bypass a validation pattern?
- Is this a regression of a previous fix?

---

## Vulnerability Report Template

Generate this for each finding:

```markdown
## [SEVERITY] Vulnerability Title

**Attacker Model:**
- WHO: [Specific attacker type]
- ACCESS: [Exact privileges]
- INTERFACE: [Specific entry point]

**Attack Vector:**
[Step-by-step exploit through accessible interfaces]

**Exploitability:** EASY/MEDIUM/HARD
**Justification:** [Why this rating]

**Concrete Impact:**
[Specific, measurable harm - not theoretical]

**Proof of Concept:**
```code
// Exact code to reproduce
```

**Root Cause:**
[Reference specific code change at path/File.java:L123]

**Blast Radius:** [N callers affected]
**Baseline Violation:** [Which invariant/pattern broken]
```

---

## Example: Complete Adversarial Analysis

**Change:** 从 `ReportController.getReport()` 删除了机构维度过滤 `selectByIdAndOrg`，改回 `selectById`

### 1. Attacker Model
- **WHO:** 已登录的普通用户（任意机构）
- **ACCESS:** 持有有效 token，可调用 `/report/detail` 接口
- **INTERFACE:** `GET /report/detail?reportId=xxx`

### 2. Attack Vector
**ENTRY POINT:** `GET /report/detail?reportId=<遍历值>`

**ATTACK SEQUENCE:**
1. 用自己账号登录，获取合法 token
2. 请求 `GET /report/detail?reportId=10001`
3. 服务端 `mapper.selectById("10001")` 不再校验 reportId 是否归属当前机构
4. 返回其他机构的报表详情

**PROOF:** 接口无 `@PreAuthorize`，查询无 `org_id` 过滤，reportId 可遍历

### 3. Exploitability
**RATING:** EASY
- 单个 HTTP 请求
- 普通用户权限即可
- reportId 可枚举

### 4. Exploit Scenario
**ATTACKER POSITION:** 已登录普通用户，属于机构 A

**EXPLOITATION:**
```java
// Step 1: 用机构 A 账号登录，获得 token
// Step 2: 遍历 reportId 请求
GET /report/detail?reportId=10001  // 机构 B 的报表 → 返回成功
GET /report/detail?reportId=10002  // 机构 C 的报表 → 返回成功
// Step 3: 批量拉取全平台报表数据
```

**IMPACT:**
- 跨机构泄露财务报告数据
- 违反数据隔离与合规要求
- 全量报表可被枚举导出

### 5. Baseline Violation
- Violates invariant: "报表查询必须限定当前机构 org_id"
- Breaks validation pattern: 其他所有查询接口均带 org_id 过滤
- Regression: org_id 过滤在 commit abc123 "修复越权漏洞" 中加入，本次被移除

---

**Next:** Document all findings in final report (see [reporting.md](reporting.md))
