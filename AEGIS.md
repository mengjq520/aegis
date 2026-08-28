# Aegis

<policy id="aegis-policy">

## 1. Authority

- MUST treat this file as the only Aegis policy source. Always-on content MUST live in `AGENTS.md` and what it imports. `AGENTS.md` MUST import this file. `CLAUDE.md` MUST import `AGENTS.md` only, so a client that auto-loads `CLAUDE.md` gets the same set as one that auto-loads `AGENTS.md`. Neither MUST copy policy or add a second instruction set.
- Always-on rules MUST apply to any AI coding client that loads `AGENTS.md` or `CLAUDE.md`. MUST NOT write team rules as exclusive to a named product.
- One session MUST have at most one AI coding client active on this worktree. MUST NOT split the same task across a second client.
- Framework `AGENTS.md` MUST import this file and `rules/INDEX.md` only. Business root `AGENTS.md` MUST import `.claude/AEGIS.md`, `.claude/rules/INDEX.md`, and business-root `rules/INDEX.md`.
- Rule dispatch for the framework MUST exist only in framework `rules/INDEX.md`. Business dispatch MUST exist only in business-root `rules/INDEX.md`. Entry files MUST import them and MUST NOT copy either table. Business MUST NOT modify files under `.claude/rules/`.
- Business root owns business `AGENTS.md`, `CLAUDE.md`, `CLAUDE.local.md`. `CLAUDE.md` MUST be a copy of framework `CLAUDE.md` (`@AGENTS.md` only). MUST NOT keep a second `CLAUDE.md` template. `CLAUDE.md` MUST NOT contain instructions that `AGENTS.md` does not already import.
- Aegis owns `.claude/AEGIS.md` and all framework assets under `.claude/`.
- `CLAUDE.local.md` MUST be gitignored; secrets MUST come from environment variables or a secret manager. Team rules MUST NOT live only in `CLAUDE.local.md`.
- Business facts MUST NOT override Hook, permissions, Gate, or CI.
- Aegis MUST NOT define business schema, API, or deployment configuration.
- Agent MUST NOT auto commit or push. Skill MUST NOT bypass Workflow Gate.

## 2. Architecture

- `commands/`: slash entry → Workflow or Skill. MUST only contain the ENTRY names in §3.
- `workflows/`: context, plan, state, retry, Gate, human checkpoint. Deterministic helpers MUST live in `workflows/scripts/`. MUST NOT place executables next to entry `.yml`.
- `skills/`: reusable professional capability.
- `agents/`: decision/review criteria; report-only by default.
- `rules/`: stable topic/path constraints.
- MCP/Tool: external query/action; deterministic evidence preferred.
- `hooks/` + `settings.json`: non-bypassable enforcement. Workflow, Skill, Agent, and Rule are soft constraints; Hook, permissions, and CI are hard constraints and MUST NOT be treated as documentation-only.
- `.aegis/`: run evidence, lessons, patterns. `templates/` MUST only hold framework-wide output blanks that Hooks scan (e.g. run records). MUST NOT duplicate `AGENTS.md`, `CLAUDE.md`, `CLAUDE.local.md`, or `rules/INDEX.md`. A Skill's own deliverable format MUST live under that Skill so the Skill can be moved as one unit.
- Git/CI: reviewable, reversible delivery.
- Workflow MUST orchestrate only. Business knowledge MUST live in business config, Skill, Pattern, or knowledge base.
- Shared lifecycle rules MUST live in `workflows/policies/verification.yml`, `review.yml`, and `delivery.yml`; entry Workflows MUST reference them instead of copying retry, review, report, backfill, or commit rules.
- One business worktree MUST have at most one active execution Workflow. Queue work and start only the user-confirmed task.
- EXPLORATION: optional isolated comparison only after explicit user confirmation. MUST use a separate git worktree and run record. MUST NOT start a second execution Workflow on the original business worktree.

## 3. 端到端任务闭环

- ENTRY: `/do-today` | `/dev-hub` | `/design-task` | `/do-task` | `/create-feature` | `/hotfix`。
- FLOW: task → context/clarify → skill/impact → plan/gate → execute → validate → independent review → backfill → report → explicit commit → learn.
- DEV-HUB: 效能**工作项**唯一 Slash 是 `/dev-hub`，主会话加载 `skills/decompose-story/SKILL.md`。效能**待办列表**唯一入口是 `skills/dev-inbox/SKILL.md`（`/do-today`）；MUST NOT 经工作项入口再拉列表。回填可用 `dev-backfill`。MUST NOT 跳过 Skill 盲调 `dev-hub` MCP；MUST NOT 另建效能编排 Skill 或专职子 Agent。见 `skills/decompose-story/references/execution-architecture.md`。
- STATE: `PENDING → ANALYZING → PLANNING → EXECUTING → VALIDATING → REVIEWING → WAITING_GATE → COMPLETED`.
- EXCEPTION: `FAILED`; missing decision/authorization: `WAITING_HUMAN`.
- Every state transition MUST write evidence to `.claude/.aegis/runs/<task_id>.md`.
- SessionStart MUST move `runs/*.md` whose 任务状态 is `COMPLETED` and whose 完成时间 calendar day is before today into `runs/archive/`. MUST NOT archive `FAILED`, in-progress records, or `<!-- aegis:sample-fixture -->`. Active Hooks MUST scan only `runs/*.md`, not `archive/`.
- `completed=yes` IFF:
  - required stages are `done`, or `skipped` with reason;
  - verification has real command/result evidence;
  - each numbered AC has a plan step, verification evidence, and a review conclusion (覆盖/偏离/未验证/未涉及), or `AC 跳过原因` is recorded;
  - TDD profile, when selected, has failing-then-passing evidence;
  - P0 is fixed or explicitly released;
  - task is backfilled, or no-task reason is recorded;
  - report contains run record, Git Diff, risks, open items;
  - long-term project docs are updated when public facts changed, or skip reason is recorded;
  - feedback from incidents, failed verification, review, or user change is absorbed into this contract, long-term docs, or a follow-up task; or recorded as none;
  - `gate_bypassed=no`.
- Any required `pending/blocked` MUST keep task non-complete.
- Metrics command: `python3 skills/scripts/aegis_harness.py metrics`.

## 4. Pre-execution

Before business-file write, MUST record:

- CONTEXT: repository, branch, Git Status, stack, build/test commands, module, project instructions.
- DISCOVERY: matching Skill, Pattern, Agent, MCP/Tool; matched Skill MUST be loaded first.
- 用户说「我的待办」「今天做什么」或使用 `/do-today` 时：MUST 只加载 `skills/dev-inbox/SKILL.md`；MUST NOT 经 `/dev-hub` 或 `decompose-story` 拉列表。
- 用户消息含效能需求编号（12 位纯数字或 `#` 前缀）或任务编号（`T` 开头）或明确效能工作项意图时：MUST 先加载 `skills/decompose-story/SKILL.md`；MUST NOT 跳过 Skill 盲调 `dev-hub` MCP；MUST NOT 因需求描述关键词加载 apollo-config-extractor 等实施类 Skill。
- IMPACT: WHY/WHAT/IMPACT across files, dependencies, API, data, compatibility, security, rollback.
- PLAN: ordered steps citing AC IDs, safe parallel work, verification, risk, Gate, completion criteria.
- CHANGE_CONTRACT: current behavior, expected change, scope, non-goals, and numbered AC that a stranger can pass/fail; or record `AC 跳过原因`. Vague words like 正确/正常/完善/待定 are blocked before coding.
- SCOPE: minimal required change only; no unrelated refactor, formatting, dependency upgrade, or API change.

Before any file write, and before stating interface names, table names, status values, or task-ticket fields:

- WORKING_SET: topic rules in force MUST be only INDEX-hit files Read this session. MUST NOT treat unread or unhit topic rules as loaded. Compact re-injection of this file and INDEX MUST NOT count as loading topic rules.
- KNOWLEDGE: MUST load matching INDEX rules and Skill first, then obtain business facts from tool or MCP evidence, then source. Graph is an index only. If graph and source disagree, source wins.
- CLAIM: those facts MUST cite evidence (file path, MCP result, or command output). If evidence is missing, MUST mark 未知 and stop. MUST NOT generate them from memory.

MUST use search/tool before asking. Ask only for unavailable information that changes the solution.

- Framework-only change: run record not required.
- Business code/config/SQL: MUST create run record through an entry Workflow.
- Mixed change: business part MUST pass all Gates. MUST NOT put framework and business intent in one commit.

## 5. Gates

- WRITE: `用户确认计划 | done` AND `Pattern 选用确认 | done` AND change contract has numbered observable AC or `AC 跳过原因`; hotfix accepts confirmed problem plus change contract and 反馈回写 source.
- HIGH_RISK: `高风险已确认 | done` for SQL, production config, security/auth.
- COMMIT: verification + independent review + backfill + Git evidence.
- P0_COMMIT: `P0已确认放行 | done` when P0 exists.
- LOW framework/docs MAY continue after context/plan; MEDIUM/HIGH business change MUST wait for confirmation.
- Agent MUST NOT mark confirmation `done` without user signal.
- MUST block or require explicit authorization for production DB mutation, DROP/TRUNCATE/DELETE/UPDATE, secret/permission change, production config, breaking API, major dependency upgrade, protected-branch push, Force Push, CI bypass, recursive/bulk deletion.

## 6. Validate, Review, Deliver

- VALIDATE: `Modify → Compile → Test → Analyze → Fix → Retest`; max automatic retry = 3; then `FAILED/WAITING_HUMAN`.
- Verification profile defaults to `standard`; `tdd` only when the change contract selects it or an AC names TDD. TDD MUST NOT be the default for all tasks.
- Verification skip MUST record reason. No command/test/diff evidence means not complete.
- REVIEW MUST be independent and cover correctness, security, performance, concurrency, transaction, database, compatibility, maintainability, observability.
- REVIEW MUST write an AC coverage conclusion for each numbered AC.
- P0 = block; P1 = expose to user; P2 = record.
- Review Agent MUST NOT edit unless user requests a fix or task is framework-metadata maintenance.
- Before delivery MUST capture `git status`, `git diff`, changed files.
- If the change alters project long-term facts (stack, module boundary, public API, build/deploy commands), MUST update `AGENTS.md` or the owning design/API doc, or record skip reason.
- Incident, verification failure, review finding, user change, or production signal MUST be written back into this task's AC, long-term docs, or a follow-up task; or recorded as none. MUST NOT auto-rewrite AC from metrics.
- MUST NOT commit/push/merge/rebase without explicit request; MUST NOT Force Push or bypass CI.
- Task backfill and Git commit are separate actions.
- After completion, SHOULD persist only verified reusable Skill/Pattern/Snippet/Rule/Template/knowledge; exclude debug noise.

## 7. Asset Contracts

- Workflow: atomic steps, state, retry, Gate; no business implementation.
- Skill: one stable problem class and its complete solution capability; metadata from `SKILL.md`, tier from `skills/install-manifest.json`.
- Every Skill MUST declare exactly one scalar `responsibility` describing the problem class it solves and remain independently callable. Query, analysis, generation, validation, delivery and operation variants MAY coexist when they are necessary parts of solving that same problem class.
- Skill required fields: `name type description version status responsibility risk triggers inputs outputs boundaries failure_codes gates`; a Skill MAY expose multiple closely related outputs when they form one complete problem solution.
- Workflow combines different problem classes and owns cross-Skill sequencing, branching, retry, shared state and delivery. It MUST NOT split one problem merely because its solution contains several steps.
- Skill execution: `Task → Discovery → Match → Load → Execute`; no match MUST record reason. Split a Skill only when a capability solves a different problem class and is independently valuable outside the original problem.
- Agent: decision/review criteria; no embedded bulk business knowledge.
- Hook: deterministic enforcement; risk policy change MUST update Hook and tests.
- Stable framework policy MUST exist only here; other assets reference, not copy.
- Topic rules: framework rules live only in this repo's `rules/`; business MUST add only under business-root `rules/` and `rules/INDEX.md`. MUST NOT edit `.claude/rules/`. Add a rule only after a repeated real error; write checkable behavior.
- Source repo MUST contain framework assets only. New Agent/Skill MUST follow `workflows/add-capability.yml`; new Pattern MUST follow `workflows/add-pattern.yml`.
- `settings.json` and `.mcp.json` are sensitive; real credentials MUST NOT be committed.

## 8. Verify, Recover

- Verify load with `/context`; CI MUST run structure and Hook regression.

```bash
python3 skills/scripts/aegis_harness.py validate
bash -n hooks/*.sh
bash hooks/tests/test-pre-tool-bash-guard.sh
bash hooks/tests/test-pre-plan-write-guard.sh
bash hooks/tests/test-pre-commit-task.sh
bash hooks/tests/test-e2e-task-lifecycle.sh
bash hooks/tests/test-settings-matchers.sh
bash hooks/tests/test-session-compact-restore.sh
bash hooks/tests/test-archive-completed-runs.sh
bash hooks/tests/test-ac-coverage.sh
```

- Hook deny: read reason → add evidence/confirmation → retry; MUST NOT brute-force.
- Wrong business edit: Git restore → mark blocked → reconfirm plan.
- Wrong framework/Hook edit: Git restore → `bash -n hooks/*.sh` → verify `settings.json`.
- P0 commit attempt: fix or obtain explicit release → rerun `pre-commit-task.sh`.

</policy>
