# Aegis

<policy id="aegis-policy">

## 1. Authority

- MUST treat this file as the only Aegis policy source. Always-on content MUST live in `AGENTS.md` and what it imports. `AGENTS.md` MUST import this file. `CLAUDE.md` MUST import `AGENTS.md` only, so a client that auto-loads `CLAUDE.md` gets the same set as one that auto-loads `AGENTS.md`. Neither MUST copy policy or add a second instruction set.
- Always-on rules MUST apply to any AI coding client that loads `AGENTS.md` or `CLAUDE.md`. MUST NOT write team rules as exclusive to a named product.
- One session MUST have at most one AI coding client active on this worktree. MUST NOT split the same task across a second client.
- Framework `AGENTS.md` MUST import this file and `rules/INDEX.md` only. Business root `AGENTS.md` MUST import `.claude/AEGIS.md` and `.claude/rules/INDEX.md`. MUST NOT copy INDEX tables. MUST NOT add domain rows to INDEX.md.
- Business root owns business `AGENTS.md`, `CLAUDE.md`, `CLAUDE.local.md`. `CLAUDE.md` MUST be a copy of framework `CLAUDE.md` (`@AGENTS.md` only). MUST NOT keep a second `CLAUDE.md` template. `CLAUDE.md` MUST NOT contain instructions that `AGENTS.md` does not already import.
- Aegis owns `.claude/AEGIS.md` and all framework assets under `.claude/`.
- `CLAUDE.local.md` MUST be gitignored; secrets MUST come from environment variables or a secret manager. Team rules MUST NOT live only in `CLAUDE.local.md`.
- Business facts MUST NOT override Hook, permissions, Gate, or CI.
- Aegis MUST NOT define business schema, API, or deployment configuration.
- Agent MUST NOT auto commit or push. Skill MUST NOT bypass Workflow Gate.

## 2. Architecture

- `commands/`: slash entry → Workflow or Skill. MUST only contain the ENTRY names in §3.
- `workflows/`: context, plan, state, retry, Gate, human checkpoint. Deterministic helpers MUST live in `workflows/scripts/`. MUST NOT place executables next to entry `.yml`.
- `skills/`: reusable professional capability. MUST NOT contain eval harness, reports, or maintainer-only gates; those live only under `maintainer/eval/`.
- `maintainer/`: framework maintainer-only assets that MUST NOT ship with Skill sync or business worktrees. Today: `maintainer/eval/` (per-Skill offline/live exams, pilot fixtures, signed reports, and eval tests; one skill → one directory under `maintainer/eval/<skill-name>/`), `maintainer/hooks-tests/` (Hook regression scripts and manual dry-run checklist), and `maintainer/workflow-scripts-tests/` (unit tests for `workflows/scripts/*.py`).
- `docs/`: help manuals for humans (e.g. onboarding). MUST NOT be imported by `AGENTS.md` / `CLAUDE.md` or referenced as runtime assets in SessionStart. Architects MAY publish links out-of-band (Wiki, GitLab Pages); MUST NOT require developers to Read docs during execution.
- `agents/`: decision/review criteria; report-only by default.
- `rules/`: stable topic/path constraints.
- MCP/Tool: external query/action; deterministic evidence preferred.
- `hooks/` + `settings.json`: non-bypassable enforcement. Workflow, Skill, Agent, and Rule are soft constraints; Hook, permissions, and CI are hard constraints and MUST NOT be treated as documentation-only.
- `.aegis/`: Raw 分三层：`runs/<task_id>.md` 为任务治理摘要（生命周期可更新）；`runs/raw/<task_id>/trace.jsonl` 为单任务不可变逐步轨迹；`runs/raw/evolutions/<evolution-id>/iter-<k>/cases/<case-id>/` 为 Skill evolution 批量 rollout 的不可变轨迹（见 `workflows/skill-evolve.yml`）。Hook 自动追加 tool call / tool output / user prompt；Agent 禁止 Write/Edit raw；全部 gitignore。Wiki 为 `wiki/`（Git 跟踪的经验知识，永不因 Skill 回滚而删除）。`templates/` 只放 §3 指定的运行记录空白件（Git 跟踪）。禁止另建 `.aegis/memory/`、`.aegis/plans/`、`.aegis/output/`。MUST NOT duplicate `AGENTS.md`, `CLAUDE.md`, `CLAUDE.local.md`, or `rules/INDEX.md`. A Skill's own deliverable format MUST live under that Skill so the Skill can be moved as one unit.
- Experience wiki (`wiki/`) MUST NOT be merged with graphify community wiki or `generate_wiki_tool` output.
- During ANALYZING, PLANNING, EXECUTING, or VALIDATING, Agent MUST NOT Read experience wiki pages. Wiki access is allowed only for `wiki-maintain`, `add-capability`, `add-pattern`, or after the execution workflow has left those states.
- Git/CI: reviewable, reversible delivery.
- Workflow MUST orchestrate only. Business knowledge MUST live in business config, Skill, Pattern, or knowledge base.
- Shared lifecycle rules MUST live in `workflows/policies/verification.yml`, `review.yml`, and `delivery.yml`; entry Workflows MUST reference them instead of copying retry, review, report, backfill, or commit rules.
- One business worktree MUST have at most one active execution Workflow. Queue work and start only the user-confirmed task.
- EXPLORATION: optional isolated comparison only after explicit user confirmation. MUST use a separate git worktree and run record. MUST NOT start a second execution Workflow on the original business worktree.

## 3. 端到端任务闭环

- ENTRY: `/do-today` | `/dev-hub` | `/design-task` | `/do-task` | `/create-feature` | `/hotfix`。
- FLOW: task → context/clarify → skill/impact → plan/gate → execute → validate → independent review → backfill → report → explicit commit → learn.
- DEV-HUB: 效能需求与任务统一加载 `skills/dev-workitem/SKILL.md`，由 `inbox/detail/plan/workitem/backfill` 模式处理；公开 Slash 为 `/dev-hub`，`/do-today` 是 `inbox` 快捷入口。一个调用只进入一个模式并按需加载；只给编号时默认 `detail`，不得推定启动或写入；用户已明确表达设计/开发/处理等工作意图且任务待启动时，由 Skill 自动 `start_task`，不设确认闸门。MUST NOT 跳过 Skill 盲调 `dev-hub` MCP；MUST NOT 另建效能编排 Skill 或专职子 Agent。见 `skills/dev-workitem/references/execution-architecture.md`。
- STATE: `PENDING → ANALYZING → PLANNING → EXECUTING → VALIDATING → REVIEWING → WAITING_GATE → COMPLETED`.
- EXCEPTION: `FAILED`; missing decision/authorization: `WAITING_HUMAN`.
- RUN-RECORD：唯一入口。新建或恢复 MUST Read `.claude/.aegis/templates/run-record.md`（源仓 `.aegis/templates/run-record.md`）并原样拷贝到 `.claude/.aegis/runs/<task_id>.md`，只填空。MUST NOT 改标题、表头、删节或另起格式。MUST NOT 在 Workflow / Skill / README 再写一份拷贝规则或第二路径。Every state transition MUST write evidence to that run file.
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
  - 经验提炼 is `done`, or `skipped` with a non-empty reason; FAILED MUST be `done` via `wiki-maintain`;
  - `gate_bypassed=no`.
- Any required `pending/blocked` MUST keep task non-complete.
- Metrics command: `python3 skills/scripts/aegis_harness.py metrics`.

## 4. Pre-execution

Before business-file write, MUST record:

- CONTEXT: repository, branch, Git Status, stack, build/test commands, module, project instructions.
- DISCOVERY: matching Skill, Pattern, Agent, MCP/Tool; matched Skill MUST be loaded first. 「匹配 Skill」MUST only list Skill names. MUST be written back from that task's `raw/<task_id>/trace.jsonl`: `Skill.tool_input.skill`, Read of project `skills/<name>/SKILL.md`, or invoke `git-commit.sh`. MUST NOT use story-class names. MUST NOT count editing a Skill as using it.
- 用户说「我的待办」「今天做什么」或使用 `/do-today` 时：MUST 只加载 `skills/dev-workitem/SKILL.md` 并进入 `mode=inbox`；MUST NOT 预读详情、计划、状态流转或回填模块。
- 用户消息含效能需求编号（12 位纯数字或 `#` 前缀）、任务编号（`T` 开头）或明确效能工作项意图时：MUST 先加载 `skills/dev-workitem/SKILL.md`，按「明确意图 → 编号类型 → 必要平台状态」选模式；只有编号时走 `detail`。MUST NOT 跳过 Skill 盲调 `dev-hub` MCP；MUST NOT 因需求描述关键词加载 apollo-config-extractor 等实施类 Skill。
- IMPACT: WHY/WHAT/IMPACT across files, dependencies, API, data, compatibility, security, rollback.
- PLAN: ordered steps citing AC IDs, safe parallel work, verification, risk, Gate, completion criteria.
- CHANGE_CONTRACT: current behavior, expected change, scope, non-goals, and numbered AC that a stranger can pass/fail; or record `AC 跳过原因`. Vague words like 正确/正常/完善/待定 are blocked before coding.
- SCOPE: minimal required change only; no unrelated refactor, formatting, dependency upgrade, or API change.

Before any file write, and before stating interface names, table names, status values, or task-ticket fields:

- WORKING_SET: INDEX 专题 = 本会话命中 `rules/INDEX.md` 表且已 Read 的文件。domain = 本会话按文件名/别名匹配且已 Read 的 `rules/domain/<stem>.md`（排除 `_*.md`）。SessionStart 的 domain 文件名列表 ≠ 已加载正文。其余未加载。Compact 回注本文件与 INDEX ≠ 已加载 INDEX 专题。未加载条款禁止当事实输出；文件不存在标未知并停止。
- KNOWLEDGE: MUST load matching INDEX rules and Skill first, then obtain business facts from tool or MCP evidence, then source. Graph is an index only. If graph and source disagree, source wins.
- Experience wiki is an index of validated-or-rejected working methods, not executable procedure. MUST NOT treat wiki pages as Skills. If wiki and Skill disagree, Skill wins during execution; the disagreement MUST be recorded into wiki on the next maintain pass.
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
- When staged business files exist and verification is not skipped, pre-commit MUST run `workflows/scripts/aegis_verify_exec.py gate` (compile + unit test, or integration profile when selected) and append a `[verify-exec]` row to the run record. Hand-written pass rows alone are insufficient.
- REVIEW MUST be independent and cover correctness, security, performance, concurrency, transaction, database, compatibility, maintainability, observability.
- REVIEW MUST write an AC coverage conclusion for each numbered AC.
- P0 = block; P1 = expose to user; P2 = record.
- Review Agent MUST NOT edit unless user requests a fix or task is framework-metadata maintenance.
- Before delivery MUST capture `git status`, `git diff`, changed files.
- If the change alters project long-term facts (stack, module boundary, public API, build/deploy commands), MUST update `AGENTS.md` or the owning design/API doc, or record skip reason.
- Incident, verification failure, review finding, user change, or production signal MUST be written back into this task's AC, long-term docs, or a follow-up task; or recorded as none. MUST NOT auto-rewrite AC from metrics.
- MUST NOT commit/push/merge/rebase without explicit request; MUST NOT Force Push or bypass CI.
- Task backfill and Git commit are separate actions.
- After completion or FAILED, MUST compile reusable failure modes and successful strategies into `.aegis/wiki/` via `wiki-maintain` (or record skip reason). `wiki-maintain` is the only writer of wiki pattern pages and `index.md`. Evolution MUST snapshot that Wiki and MUST NOT compile a second wiki from evaluation outcomes. MUST NOT persist debug noise. Skill updates MUST go through `add-capability` / `add-pattern` with wiki-informed atomic proposal and validation gating; rejected Skill edits MUST roll back Skill files while wiki `skill-impact.md` keeps the rejection.

- Skill/Pattern 行为演化 MUST 在结构验证之外提供任务级配对评测：学习、验证、留出案例隔离，同模型/环境/预算比较旧版与候选版；严格改善且无超阈值退化、无候选严重错误才可推荐采用。评测不替代用户采用确认。纯元数据修改或 Agent 资产可记 `not_applicable` 和理由；缺少真实案例的行为修改 MUST 记 `PendingEvaluation`，不得宣称收益或记 Accepted，候选 MUST NOT 留在正常发现/加载路径。
- 评测报告 MUST 关联数据集版本、两版能力版本、逐例结果与原始证据；留出结果只用于最终核验，不得用来反复调优。拒绝提案保留 diff、报告与原因；回滚 MUST 只恢复本次提案前快照，禁止覆盖用户原有改动。结构检查通过不等于效果提升。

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
- Topic rules: INDEX 命中文件只在 `rules/` 且不在 `domain/`。domain 只在 `rules/domain/*.md`（排除 `_*.md`），禁止写入 INDEX.md。业务仓可写仓根 `rules/domain/`；产品 fork 可写框架 `rules/domain/`。禁止改 `.claude/rules/INDEX.md`。只在反复真错过之后新增条款。
- Source repo MUST contain framework assets only. New Agent/Skill MUST follow `workflows/add-capability.yml`; new Pattern MUST follow `workflows/add-pattern.yml`.
- `settings.json` and `.mcp.json` are sensitive; real credentials MUST NOT be committed.

## 8. Verify, Recover

- Verify load with `/context`; CI MUST run structure and Hook regression.

```bash
python3 skills/scripts/aegis_harness.py validate
bash -n hooks/*.sh
bash maintainer/hooks-tests/test-session.sh
bash maintainer/hooks-tests/test-pre-tool.sh
bash maintainer/hooks-tests/test-post-tool.sh
bash maintainer/hooks-tests/test-dispatch.sh
bash maintainer/hooks-tests/test-graphify-bin.sh
bash maintainer/hooks-tests/test-ac-coverage.sh
python3 -m unittest discover -s maintainer/workflow-scripts-tests -p 'test_aegis_*.py' -v
python3 -m unittest discover -s maintainer/eval/tests -p 'test_*.py' -v
python3 workflows/scripts/aegis_evolution_rollout.py status --help >/dev/null
bash workflows/scripts/aegis-sync-claude.sh --diff >/dev/null
```

- Hook deny: read reason → add evidence/confirmation → retry; MUST NOT brute-force.
- Wrong business edit: Git restore → mark blocked → reconfirm plan.
- Wrong framework/Hook edit: Git restore → `bash -n hooks/*.sh` → verify `settings.json`.
- P0 commit attempt: fix or obtain explicit release → rerun `hooks/pre-tool.sh pre-commit-task`.

</policy>
