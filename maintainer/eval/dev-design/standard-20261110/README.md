# dev-design 官方格式与步骤化修订

当前修订完成，状态 PendingEvaluation，现行 skills/dev-design 尚未启用候选。

## 本轮复查与优化

- description 聚焦软件设计成果和触发场景，增加官方 argument-hint 与正文 $ARGUMENTS。
- 按需选择一份专业步骤，补充未指定深度时的选择依据。
- 新建设计和已有成果整理分支明确，整理时保留来源结论与已有评审记录。
- 脚本定位使用官方 CLAUDE_SKILL_DIR；其他客户端依已读取的 SKILL.md 定位。
- 说明脚本无默认写入、成功条件与建立父目录步骤；参数以独立 argv 传入。
- 既有文档优先原位置修订；独立设计复用项目惯例或使用明确默认路径。
- 修复路径脚本将不存在主文档判为引用检查成功的问题。
- 治理规则继续留在外层，不向 Skill 新增 gates、failure_codes 或非标准顶层字段。

## 文件

candidate/ 是完整待采用 Skill；before-followup/ 保存本轮优化前候选；proposal.diff 相对现行版本；candidate-sha256.json 固定候选身份；validation.json 记录本轮 8 项静态与脚本检查。

## 官方依据与限制

完整读取 https://code.claude.com/docs/zh-CN/skills 及其 Markdown 版本（2026-11-10）。官方允许任务型与参考型 Skill；步骤型来自用户需求。没有使用额外工具预授权、模型覆盖、动态 shell 注入或 fork。

argument-hint 是 Claude Code 字段，直接上传 claude.ai/API 时需移除此字段；正文的 Claude Code 变量在其他宿主上也需要适配，不能据此宣称跨宿主已验证。

实际运行中的 skills/dev-design 仍为旧版，包含自订顶层契约与强制平台前置。当前 AEGIS.md §6 行为评测限制及 §7 旧元数据要求尚待完成评测与契约整合。本轮未绕过、修改这些框架政策，也未改动其他 Skill。
