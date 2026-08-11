# Aegis

<policy id="aegis-policy">

## 1. Authority

- MUST treat this file as the only Aegis policy source; `.claude/CLAUDE.md` only imports it.
- Business root owns `AGENTS.md`, `CLAUDE.md`, `CLAUDE.local.md`.
- Aegis owns `.claude/AEGIS.md` and all framework assets under `.claude/`.
- `CLAUDE.local.md` MUST be gitignored; secrets MUST come from environment variables or a secret manager.
- Business facts MUST NOT override Hook, permissions, Gate, or CI.
- Aegis MUST NOT define business schema, API, or deployment configuration.
- Agent MUST NOT auto commit or push. Skill MUST NOT bypass Workflow Gate.

## 2. Architecture

- `commands/`: entry → Workflow.
- `workflows/`: context, plan, state, retry, Gate, human checkpoint.
- `skills/`: reusable professional capability.
- `agents/`: decision/review criteria; report-only by default.
- `rules/`: stable topic/path constraints.
- MCP/Tool: external query/action; deterministic evidence preferred.
- `hooks/` + `settings.json`: non-bypassable enforcement.
- `.aegis/`: run evidence, lessons, patterns.
- Git/CI: reviewable, reversible delivery.
- Workflow MUST orchestrate only. Business knowledge MUST live in business config, Skill, Pattern, or knowledge base.

## 3. 端到端任务闭环

- ENTRY: `/do-today` | `/do-task` | `/create-feature` | `/hotfix`.
- FLOW: task → context/clarify → skill/impact → plan/gate → execute → validate → independent review → backfill → report → explicit commit → learn.
- STATE: `PENDING → ANALYZING → PLANNING → EXECUTING → VALIDATING → REVIEWING → WAITING_GATE → COMPLETED`.
- EXCEPTION: `FAILED`; missing decision/authorization: `WAITING_HUMAN`.
- Every state transition MUST write evidence to `.claude/.aegis/runs/<task_id>.md`.
- `completed=yes` IFF:
  - required stages are `done`, or `skipped` with reason;
  - verification has real command/result evidence;
  - P0 is fixed or explicitly released;
  - task is backfilled, or no-task reason is recorded;
  - report contains run record, Git Diff, risks, open items;
  - `gate_bypassed=no`.
- Any required `pending/blocked` MUST keep task non-complete.
- Metrics command: `python3 skills/scripts/aegis_harness.py metrics`.

## 4. Pre-execution

Before business-file write, MUST record:

- CONTEXT: repository, branch, Git Status, stack, build/test commands, module, project instructions.
- DISCOVERY: matching Skill, Pattern, Agent, MCP/Tool; matched Skill MUST be loaded first.
- IMPACT: WHY/WHAT/IMPACT across files, dependencies, API, data, compatibility, security, rollback.
- PLAN: ordered steps, safe parallel work, verification, risk, Gate, completion criteria.
- SCOPE: minimal required change only; no unrelated refactor, formatting, dependency upgrade, or API change.

MUST use search/tool before asking. Ask only for unavailable information that changes the solution.

- Framework-only change: run record not required.
- Business code/config/SQL: MUST create run record through an entry Workflow.
- Mixed change: business part MUST pass all Gates.

## 5. Gates

- WRITE: `用户确认计划 | done` AND `Pattern 选用确认 | done`; hotfix accepts confirmed problem.
- HIGH_RISK: `高风险已确认 | done` for SQL, production config, security/auth.
- COMMIT: verification + independent review + backfill + Git evidence.
- P0_COMMIT: `P0已确认放行 | done` when P0 exists.
- LOW framework/docs MAY continue after context/plan; MEDIUM/HIGH business change MUST wait for confirmation.
- Agent MUST NOT mark confirmation `done` without user signal.
- MUST block or require explicit authorization for production DB mutation, DROP/TRUNCATE/DELETE/UPDATE, secret/permission change, production config, breaking API, major dependency upgrade, protected-branch push, Force Push, CI bypass, recursive/bulk deletion.

## 6. Validate, Review, Deliver

- VALIDATE: `Modify → Compile → Test → Analyze → Fix → Retest`; max automatic retry = 3; then `FAILED/WAITING_HUMAN`.
- Verification skip MUST record reason. No command/test/diff evidence means not complete.
- REVIEW MUST be independent and cover correctness, security, performance, concurrency, transaction, database, compatibility, maintainability, observability.
- P0 = block; P1 = expose to user; P2 = record.
- Review Agent MUST NOT edit unless user requests a fix or task is framework-metadata maintenance.
- Before delivery MUST capture `git status`, `git diff`, changed files.
- MUST NOT commit/push/merge/rebase without explicit request; MUST NOT Force Push or bypass CI.
- Task backfill and Git commit are separate actions.
- After completion, SHOULD persist only verified reusable Skill/Pattern/Snippet/Rule/Template/knowledge; exclude debug noise.

## 7. Asset Contracts

- Workflow: atomic steps, state, retry, Gate; no business implementation.
- Skill: professional capability; metadata from `SKILL.md`, tier from `skills/install-manifest.json`.
- Skill required fields: `name type description version status risk triggers boundaries`; core adds `inputs outputs failure_codes gates`.
- Skill execution: `Task → Discovery → Match → Load → Execute`; no match MUST record reason.
- Agent: decision/review criteria; no embedded bulk business knowledge.
- Hook: deterministic enforcement; risk policy change MUST update Hook and tests.
- Stable framework policy MUST exist only here; other assets reference, not copy.
- Source repo MUST contain framework assets only. New Agent/Skill/Workflow MUST follow `workflows/add-*.yml`.
- `settings.json` and `.mcp.json` are sensitive; real credentials MUST NOT be committed.

## 8. Verify, Recover

- Verify load with `/context`; CI MUST run structure, Hook, and Workflow regression.

```bash
python3 skills/scripts/aegis_harness.py validate
bash -n hooks/*.sh
bash hooks/tests/test-pre-tool-bash-guard.sh
bash hooks/tests/test-pre-plan-write-guard.sh
bash hooks/tests/test-pre-commit-task.sh
bash hooks/tests/test-e2e-task-lifecycle.sh
bash hooks/tests/test-settings-matchers.sh
node --test workflows/tests/*.test.js
```

- Hook deny: read reason → add evidence/confirmation → retry; MUST NOT brute-force.
- Wrong business edit: Git restore → mark blocked → reconfirm plan.
- Wrong framework/Hook edit: Git restore → `bash -n hooks/*.sh` → verify `settings.json`.
- P0 commit attempt: fix or obtain explicit release → rerun `pre-commit-task.sh`.

</policy>
