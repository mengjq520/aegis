---
name: setup-pstack
description: 配置 aegis 各角色使用的模型及其推理预算。检测当前可用模型，并写入一条始终生效的规则以覆盖技能默认配置。适用于 /setup-pstack、"configure pstack models"、"pstack budget" 或更改模型选择。
---

# 配置模型

写入各角色的模型配置，每个角色一行。文件是 `~/.claude/rules/pstack-models.md`，Claude Code 在每次新会话自动加载 `~/.claude/rules/` 下的所有文件。若该文件不存在，也读一下 `~/.agents/pstack-models.md`（旧版曾写入该路径）。其他框架见 `../aegis-mode/references/harness-other.md`。

## 步骤

### 1. 检测可用模型

`Agent` 工具接受的模型名是别名 `opus`、`fable`、`sonnet`、`haiku`，也可用完整模型名。以当前会话能传给 `Agent` 的模型为准。检测不到时，请用户说明有权使用哪些。切勿写入未经确认可用的模型名。别名 `inherit-parent` 和 `auto` 始终有效，都表示该角色跑在父模型上。

### 2. 加载当前状态

文件已存在就读取，把其中的 `# budget` 行与各角色值当作当前选择，否则从下面步骤 5 的默认值开始。角色名不在步骤 5 里的行是已废弃角色，直接删除并告诉用户。含 Cursor 模型名（带 `-xhigh-fast`、`-high-fast` 后缀）或 `gemini-*` 的值，在 Claude Code 里无法解析，替换为该角色的默认值并说明。

### 3. 设定预算并确认

**(a) 询问推理预算。** 用 `AskUserQuestion` 提三个选项，标签保持原样，已有预算就说明当前值，没有就说明 `large` 是默认。

- `large — xhigh reasoning`
- `medium — high reasoning`
- `small — medium reasoning`

**(b) 应用预算。** 每个角色的目标档位是它的默认档位按预算平移：`large` 不变，`medium` 降一档，`small` 降两档，档位阶梯为 `xhigh` > `high` > `medium` > `low`，没有角色高于 `xhigh`。评审类角色（`arena runners`、`arena cross-judge pool`、`interrogate reviewers`）的席位保持列出的档位，不随预算平移。重新运行时，保留用户此前手动改过的角色。

**(c) 展示并确认。** 列出每个角色及其模型，标出不在检测集合里的模型名，并列出步骤 2 删掉的每一行。问用户是否按当前配置生效或修改某个角色，选项是检测到的模型加 `inherit-parent` 和 `auto`。

### 4. 校验

写入的每个模型名都必须在检测集合里，档位不超过 `xhigh`。`inherit-parent` 和 `auto` 始终通过。选中的模型名不可用，就停下来重新问用户。

### 5. 写入规则

覆盖整个文件，保证重复运行幂等。值可带 `@档位` 后缀，档位作为 `Agent` 调用的 `effort`。从第一行 `#` 注释开始写，不写 frontmatter。

```
# aegis model configuration. One line per role. Delete a line to fall back to the skill default.
# `inherit-parent` or `auto` as a value: the role runs on the parent chat model (omit the subagent `model`).
# A value may end in `@low|medium|high|xhigh`, passed as the Agent call's `effort`.
# defaults: 3
# budget: large (xhigh)
feature, refactoring: opus @xhigh
bug-fix: opus @xhigh
perf-issue: opus @xhigh
hillclimb: opus @xhigh
judgment and prose: opus @xhigh
arena runners: opus @high, fable @high, sonnet @high
arena cross-judge pool: opus @high, fable @high
swarm workers: opus @high
interrogate reviewers: opus @high, fable @high, sonnet @high
```

### 6. 确认完成

告诉用户写入的具体路径。配置在新会话中生效。重新运行本技能即可更新。

### 7. 提供验证技能（可选）

检查项目是否已具备驱动真实应用来验证改动的机制（例如 `verify-*` 技能或现有测试框架）。没有就问用户一次：「是否需要创建一个项目级验证技能，让代理能像用户一样操作应用并验证改动有效？我可以通过 /create-verification-skill 生成。」同意就调用它，拒绝就继续，不再追问。

### 8. 提供形式化验证技能（可选）

检查项目是否已有形式化验证技能。没有就问用户一次：「是否需要创建一个形式化验证技能，让代理证明代码的关键属性在作用域内的所有情况下均成立，而不仅限于测试覆盖的用例？我可以通过 /create-formal-verification-skill 生成。」同意就调用它，拒绝就继续，不再追问。
