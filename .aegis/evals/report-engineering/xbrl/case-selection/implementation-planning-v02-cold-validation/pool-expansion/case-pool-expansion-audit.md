# Case Pool Expansion Audit — STEP 06-U1

**Audited:** 2026-09-20T17:30:00+08:00

## Sources Checked

| Source | Result |
|--------|--------|
| xbrl-report Git log (T2026*) | 100+ commits scanned |
| STEP 06-L0 candidate pool | 8 entries reused |
| CASE_CANDIDATES.md | 6 entries cross-ref |
| case-registry.yaml | 3 registered cases |
| dev-hub MCP | timeout — not used for discovery |

## Discovery Funnel

| Stage | Count |
|-------|-------|
| Raw git task mentions | ~45 unique T2026 tasks |
| After dedup / merge | 22 canonical requirement groups |
| After exclusion (001/002/003/infra) | 18 |
| New canonical registrations | 8 (CASE-XBRL-004~011) |
| Legacy pool retained | 7 |
| Total expanded pool | 15 active + 4 review/ineligible |

## Exclusion Reasons (top)

- Already registered / contaminated: 3
- Non report engineering: 2
- Golden diff confidence low: 1
- Weak planning evaluability: 1
- Multi-topic / duplicate family: 2

## Guard Checks

| Check | Result |
|-------|--------|
| Final Planning Answer viewed | **false** |
| Final Patch Detail viewed | **false** |
| v0.2 tested | **false** |
| v0.2 modified | **false** |
| Selection Policy modified | **false** |
| Eligibility gate modified | **false** |
| Rule-coverage-driven search | **false** |
