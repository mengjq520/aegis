### Authoring or modifying a skill（编写或修改技能）

**你负责技能的声音。**

1. 使用你的技能创作技能：Cursor 里是 **create-skill**（内置），其他地方用 Anthropic 的 `skill-creator`。两者都没有时，遵循 agentskills.io 的 Agent Skills 格式。
2. 校验技能：frontmatter 有 `name` 和 `description`，引用的文件存在，跨技能链接可解析。
3. 结构性改动要测试用例。主观改动跳过。
4. 运行 **Opening a PR**。

拿不准就删。只保留能改变决策的文字。直接说做什么，省掉理由。只有规则删去理由会让人困惑时才解释。语气与范围匹配。按 **encode-lessons-in-structure** 原则技能指向结构性来源（类型、README、配置）。按路径委派给其他技能，不要复述。屡次遇到但没有被固化的工作流 → 提议新技能。

**回复：** 技能摘要、关键设计决策、校验说明。
