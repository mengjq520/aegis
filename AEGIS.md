# Aegis

<policy id="aegis-policy">

## 1. Authority

- 本文件是唯一常驻政策。`AGENTS.md` 只导入本文件和 `rules/INDEX.md`。`CLAUDE.md` 只导入 `AGENTS.md`。禁止把这些规则抄进第二份说明。
- 规则适用于任何加载上述文件的 AI 编程客户端。一个工作区同时只开一个客户端。
- 业务仓拥有自己的 `AGENTS.md`、`CLAUDE.md` 和被 gitignore 的 `CLAUDE.local.md`。业务 `CLAUDE.md` 只能是 `@AGENTS.md`。密钥来自环境变量。业务事实不能覆盖 Hook、权限、Gate 或 CI。
- Aegis 不定义业务库表、接口或部署。Agent 不自动 commit 或 push。Skill 不绕过 Workflow Gate。

## 2. Architecture

- `commands/` 只放 §3 的用户入口，外加只执行单个平台节点的 `/flow-command`。
- `workflows/` 负责编排、政策和 `scripts/`。
- `skills/<name>/` 是 Claude 的技能发现目录。Skill 必须留在这里，同步到业务仓时原样复制到 `.claude/skills/<name>/`。禁止把 Skill 挪到其他目录。
- `maintainer/` 放评测、Hook 测试和工作流脚本测试，不随 Skill 同步发出。
- `docs/` 给人看。不要从 `AGENTS.md` 或 SessionStart 导入。
- `agents/` 默认只出报告。`rules/` 按 `rules/INDEX.md` 命中后加载。
- `hooks/` 和 `settings.json` 是硬约束。Workflow、Skill、Agent、Rule 是软约束。
- `.aegis/runs/<task_id>.md` 是运行记录。`runs/raw/` 只由 Hook 追加。Agent 禁止写 raw。禁止另建 `.aegis/memory/`、`plans/`、`output/`。
- 经验 wiki 在 `wiki/`。不要和 graphify 的输出混在一起。ANALYZING、PLANNING、EXECUTING、VALIDATING 期间禁止阅读，除非当前就是 `wiki-maintain`、`add-capability` 或 `add-pattern`。
- 一个业务工作区同时只跑一条执行流程。对照实验必须换工作区，并且先得到用户确认。

## 3. Loop

- 用户入口：`/do-today`、`/dev-hub`、`/design-task`、`/do-task`、`/create-feature`、`/hotfix`。`/flow-command` 只执行平台已经下发的一个节点。
- 顺序：任务 → 上下文 → Skill → 计划与 Gate → 执行 → 验证 → 审查 → 回填 → 报告 → 明确提交 → 经验提炼。
- 出现效能编号或 `/do-today` 时，只加载 `skills/dev-workitem/SKILL.md`。只有编号时走 `detail`，不启动、不写入。用户已经要求设计或开发、且任务待启动时，才自动 `start_task`。它只改平台状态。普通业务文件按运行记录里的计划修改。Hook 只拦截高风险路径和危险命令。
- 状态：`PENDING → ANALYZING → PLANNING → EXECUTING → VALIDATING → REVIEWING → WAITING_GATE → COMPLETED`。缺授权是 `WAITING_HUMAN`。失败是 `FAILED`。
- 运行记录从 `.aegis/templates/run-record.md` 原样复制到 `.aegis/runs/<task_id>.md` 再填空。业务代码、配置和 SQL 必须有这份记录。只改框架时不需要。两类意图不要放进同一次提交。
- SessionStart 把完成日期早于今天的 COMPLETED 记录归档。FAILED、进行中和样例记录不归档。
- `completed=yes` 的判定只写在 `workflows/policies/delivery.yml`。任一必需项为 pending 或 blocked，任务就未完成。

## 4. Before writing

- 写业务文件前记录上下文、命中的清单 Skill、影响面、可判定的编号验收和最小范围。正确、正常、完善、待定这类词不能当验收。
- 运行记录里的 Skill 名必须来自该任务轨迹，不能用来源类别名充数。
- 规则和 domain 文件要先 Read 再用。SessionStart 给出的文件名不是已加载正文。没有证据就标未知并停止。不要编造接口名、表名或任务单字段。
- 执行中 Skill 优先于 wiki。源码优先于图谱。Read、Grep 和用户消息不注入图谱；命中图谱关键词时 Read `rules/common/graphify.md`。

## 5. Gates

- WRITE：计划、Pattern 和编号验收写在运行记录里，由 Agent 遵守。Hook 不拦截普通业务文件。
- HIGH_RISK：SQL、生产配置、安全鉴权由 Hook 拦截，运行记录须有「高风险已确认 | done」。
- COMMIT：验证、独立审查、回填和 Git 证据，细则见 `delivery.yml`。
- 存在 P0 时，修复或明确放行之后才能提交。
- 没有用户信号，不能把确认标成 done。
- 需要用户确认或做决定时，用 2–4 个互斥编号选项提问，推荐项放第一项。规则或上下文已经确定的值不再问。
- 生产库写入、DROP/TRUNCATE/DELETE/UPDATE、密钥、破坏性接口、大版本升级、受保护分支 push、force push、绕过 CI，以及构建缓存 allowlist 之外的递归删除，都必须拦截或先取得明确授权。

## 6. Delivery

- 自动验证最多 3 次，然后进入 `FAILED` 或 `WAITING_HUMAN`。TDD 不是默认档。
- 已暂存业务文件时，除非验证被跳过并写了原因，否则提交前运行 `workflows/scripts/aegis_verify_exec.py gate`。
- 审查必须独立，覆盖 `workflows/policies/review.yml`，并给每个 AC 结论。P0 阻断，P1 交给用户，P2 只记录。
- 没有明确请求，不 commit、push、merge、rebase。回填和提交是两件事。
- 经验提炼和 Skill 演化规则见 `delivery.yml`。

## 7. Assets

- 清单内 Skill 解决一个问题类，并声明一个 `responsibility`，以及 `name type description version status risk triggers inputs outputs boundaries failure_codes gates`。
- 未进入 `skills/install-manifest.json` 的 Skill 仍放在 `skills/<name>/`，并设置 `disable-model-invocation: true`，避免被用户语句自动选中。按名字加载不受影响。
- 架构节点的共同约束在 `workflows/policies/architecture-node-contract.md`。节点正文不各写一份。
- 新的清单 Skill 走 `workflows/add-capability.yml`。新 Pattern 走 `workflows/add-pattern.yml`。
- 专题规则只在反复真错过之后再加。不要把 domain 行写进 `rules/INDEX.md`。
- `settings.json` 和 `.mcp.json` 不提交真实凭据。

## 8. Recover

- 校验命令清单在 `workflows/policies/delivery.yml` 的 `verify`。
- Hook 拒绝后先读原因，补证据或确认，再重试。不要连试绕过。
- 错误的业务改动先还原，标 blocked，再确认计划。
- 错误的 Hook 改动先还原，执行 `bash -n hooks/*.sh`，并核对 `settings.json`。

</policy>
