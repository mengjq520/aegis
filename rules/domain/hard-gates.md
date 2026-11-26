---
description: 实现交付检查清单、门禁、验证、宣称完成
alwaysApply: false
---

# 实现与交付检查清单

> 任务分类、Flow 选择、规则适用关系和全局门禁统一以 `.claude/CLAUDE.md` 为准。本文档只提供执行检查，不重复定义专项规则。

## 开始实现前

- [ ] 已识别任务涉及的全部变更类型，并确定需要执行的专项规则。
- [ ] 已按 `.claude/CLAUDE.md` `[FLOW-SELECTION]` 确定 Light、Standard 或 Full。
- [ ] 当前 Flow 必需产物已生成；Spec 已审批，适用的 Tasks（Standard/Full）也已审批，审批 hash 与当前文件一致。
- [ ] State 使用 Schema v2，workflow_version/state_version 与当前路由一致；推进时使用 `--expect-state-version`。
- [ ] Spec 中的待澄清项已经解决；没有影响方案或安全性的未确认假设。
- [ ] 已识别接口、菜单、权限、SQL、序列、配置和构建等配套资产。
- [ ] 资金、状态流转、权限或敏感数据风险已经显式标注。

## 实现过程中

- [ ] 严格按已确认的 Spec 和适用的 Tasks 实施，没有擅自扩大范围。
- [ ] 发现目标变化时，已停止实现并返回 `scope_changed`；只在新 revision 更新和重新审批 Spec 和适用的 Tasks。
- [ ] 实际改动文件、关键决策、踩坑和知识发现已记录到 Light/Standard 的 result 或 Full 的 log，未修改当前 revision 已批准的 Spec 和适用的 Tasks。
- [ ] 未覆盖、删除或回滚用户已有的无关改动。
- [ ] 未绕过测试、Hook 或命中的专项规则。

## 专项资产检查

- [ ] 功能代码：对照 `code-standards.md` 全文件逐条通过
- [ ] 功能代码：对照 `coding-style.md` 全文件逐条通过
- [ ] 功能代码：对照 `security.md` 全文件逐条通过
- [ ] 接口：对照 `permission-script.md` 全文件逐条通过
- [ ] SQL：对照 `sql-standards.md` 全文件逐条通过；存在 deploy SQL 时，已确认 plan 与当前 revision/hash/四库/模式/DDL 风险/配置一致，执行报告为 PASS
- [ ] 序列/ID：对照 `sequence.md` 全文件逐条通过
- [ ] 代码落点：对照 `architecture.md` 全文件逐条通过

## 宣称完成前

- [ ] Spec 功能点和适用的 Tasks 已逐项核对；Light 的简短实施清单及 result 证据也已核对，未完成项和偏差均已明确报告。
- [ ] Verify/Review 各次尝试均生成独立结构化 Stage Result，且其路径和 Hash 已绑定到 completed_stages。
- [ ] 已执行与本次改动直接相关的验证，并保留实际命令和结果。
- [ ] 所有必要配套资产均已交付，没有依赖口头承诺的后续补充项。
- [ ] 资金、状态流转、权限和安全风险已完成人工审查或明确标为阻塞项。
- [ ] 未将“静态阅读无异常”“理论上可行”当作完成证据。
- [ ] 如需 commit，用户已经明确授权，并已分别确认业务仓库和 `.claude/` 仓库的提交范围。

## 设计方案自动审核（B0）

- [ ] 设计方案（设计决策、DDL/脚本、接口、ETL、AC）成型且用户确认后，**在进入建单或开发之前**，自动派独立子 agent 审核方案；
- [ ] 审核项至少包含：与现有代码事实是否一致（类/方法/字段/行为）、是否遗漏必要改动点、AC 是否可观测可验证、风险是否覆盖（并发/事务/空值/版本语义/多库方言/跨仓库）；
- [ ] 输出 P0/P1/P2；P0 必须修复，P1 必须修复或由用户确认放行；
- [ ] 审核意见回写设计方案后方可进入下一阶段。

## 开发完成与提交门禁（B1–B4）

### B1 提交前自动门禁（Hook 自动执行）

由 `.claude/hooks/pre-commit-biz-guard.sh` 在 `git commit` 前自动执行 `check-biz-guard.py`：

- SQL 脚本：五库同名脚本齐全、DM 为 GBK、其余 UTF-8、行尾一致、增量脚本含列存在性判断、无 `exit;`；
- ETL XML：每个 `<![CDATA[...]]>` 只含一条 SQL、事务 `Begin/Commit` 之间无 `create/drop table`；
- 未跟踪业务文件提示。

不通过时阻断提交；确需豁免须人工确认后设置环境变量 `AEGIS_BIZ_GUARD_SKIP=1`。

### B2 影响面检查（每张任务单开发完成后）

- [ ] 列出改动涉及的对外 HTTP 接口、RPC `@CloudService`、跨模块 DTO 与公共模型；
- [ ] 对改名或删改的 RPC DTO 字段，检索全部调用方，列出需同版本发布的模块与仓库；
- [ ] 涉及跨仓库（`isms6-etlmodu`、`isms6-ares` 等）时，写明各仓库提交与上线顺序。

### B3 审核门禁

- [ ] 每张任务单开发完成后，派独立子 agent 对照设计方案审查改动，输出 P0/P1/P2；
- [ ] P0 必须修复；P1 必须修复或由用户确认放行；
- [ ] 需求级输出 AC 覆盖表（覆盖/偏离/未验证），偏离项须有说明或另开任务。

### B4 交付前清单

- [ ] 编译/构建通过，记录命令与结果；
- [ ] B3 审核通过；
- [ ] 任务单已回填（修改说明/修改文件/自测说明/测试建议/表结构变更等）；
- [ ] 未跟踪业务文件已确认（`git ls-files --others --exclude-standard`）；
- [ ] 提交文件范围与任务一致；框架改动（`.claude/`）与业务改动分开提交；
- [ ] 推送、基线同步、多版本同步分别由用户确认。
