# 上游对齐记录

上游：<https://github.com/backnotprop/pstack>（入口 `skills/poteto-mode`）。对齐规则见 `skills/aegis-mode/references/aegis-alignment.md`，清单见同目录 `aegis-alignment.json`。

## 当前对齐

| 项 | 值 |
|---|---|
| 上游提交 | `a1940ee2ebf6759bf801878b114f895d40dd0e50` |
| aegis 基线 | `554ca3a`（20261130 分支） |
| 上游原则 | 24 条，全部保留 |
| 上游 playbook | 22 个，全部保留 |

## 采纳与拒绝

| 变化 | 决定 | 理由 |
|---|---|---|
| 路由、叶子原则、playbook、worker.md、子代理读路由 | 采纳 | 骨架 |
| 中文化与 Claude Code 适配 | 采纳 | 使用环境 |
| Dev Hub 层（锚点、写入门禁、3 个 playbook、4 条领域原则） | aegis 自有 | 业务治理，不被上游覆盖 |
| `scripts/gate/` 门禁校验器 | aegis 自有 | 把重复指令编码进结构 |
| 去掉路由的 `disable-model-invocation: true` | aegis 自有 | 业务仓库需要稳定进入路由，不依赖手动斜杠 |
| 增加 `UserPromptSubmit` hook 自动注入 | aegis 自有 | 业务仓库需要稳定进入路由，不依赖手动斜杠 |
| 需求理解稿由 `check_understanding.py` 校验后才生成需求文档骨架，模板内嵌于 `render_skeleton.py` | aegis 自有 | 批量运行只有弱模型，委派反证、读取顺序与疑点保留无法依赖模型判断，按 encode-lessons-in-structure 改为脚本门禁 |
| `PreToolUse` hook `requirements_gate.py` 拦截 requirements.md 的写入 | aegis 自有 | 弱模型会整段跳过 playbook 与校验脚本，只有宿主执行的检查不依赖模型选择 |
| 提交统一走 `git-commit`（公司模板），代理直接提交但不推送 | aegis 自有 | 公司 Git Hook 要求模板提交，推送由人执行；`settings.json` 禁止直接 `git commit` 与 `git push` |
| Dev Hub intake 先产出需求理解稿，再由 `requirements-spec` 成文 | aegis 自有 | 防止文档模板结构主导需求分析；对应 poteto Investigation 先解释后结论 |

此前的 `SYNC-LOG.md` 是第三方镜像的同步日志，与 aegis 无关，已移除。
