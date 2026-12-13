# 子代理与模型调用参考

仅当实际需要委派子代理时读取。以下设置不改变当前节点的权限和范围。

**每次 `Agent` 调用的默认值。** `run_in_background: true`、仅在任务确需且允许访问 MCP 时选择支持 MCP 的 `subagent_type`，只读调查优先遵守当前节点的工具限制、传文件指针而非内联上下文、每个角色显式指定模型（包括项目 worker）。`/aegis-mode setup-aegis` 写模型设置文件 `~/.claude/rules/aegis-models.md`，Claude Code 每次新会话自动加载。其中每角色的行覆盖下面的默认值和路由技能（`arena`、`swarm`、`interrogate`）中的角色模型，没写行的角色保留默认值。角色值可带推理档位后缀，如 `opus @xhigh`，档位作为 `Agent` 调用的 `effort`。值为 `inherit-parent` 或 `auto` 的角色跑在父模型上，此时省略 `model`。每个代码 playbook 读自己那一行（`feature, refactoring`、`bug-fix`、`perf-issue` 或 `hillclimb`），散文与判断读 `judgment and prose`，琐碎的机械性编辑读 `swarm workers`。

- 代码、散文与判断用 `opus @xhigh`。仅使用 setup-aegis 认可且宿主可用的家族或继承父模型。
- 琐碎的机械性编辑：`opus @high`。
- 多样化评审与设计评审组：使用 `opus @high`、`fable @high`、`sonnet @high`，交叉评审默认只用前两席。

**Fable 是例外。** 只有当用户为此任务点名它，或同一简报在 `opus @xhigh` 上的两次运行都未通过检查时，才能让它脱离评审组单独运行。说明是哪种。仅凭难度不够格。

**让模型匹配任务。** 从角色行或默认值出发，保持其模型家族，按任务需要设定档位。评审组席位保持列出的档位。其他角色：最难最微妙的工作升一档（最高到 `xhigh`），判断类降一档，例行工作降两档或更多。没有角色高于 `xhigh`。验证永远跑在 `swarm workers` 的模型上。若 `Agent` 工具拒绝某个模型名，绝不再传第二次。依次回退到：角色行或默认值 → 调用技能的 fallback → 同家族最接近的合法名 → 省略 `model`。并说明此事。

每个子代理的工作都归你负责。审 diff，自己写总结。第二意见就是在另一个模型家族上跑同一个提示词。

**默认用全新子代理。** 修复轮、后续跟进、重试或下一个队列项，都交给带原简报、所有后来的指令以及前一代理报告和分支的全新子代理。只有当工作需要留在该代理里的昂贵状态（它的 checkout、未提交的改动、它仍在跑的进程）时才恢复既有子代理。
