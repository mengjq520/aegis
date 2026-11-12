# dev-design 与 design-delivery 修复及串联评测

本轮只修改两份 Skill 及其必要参考文件。现行源文件已修复；未修改 Workflow、dev-workitem、检查器、平台配置或安装清单。

## 修复结果

- dev-design 默认在设计阶段制作并检查 Word；修订时同步，合订本也在设计阶段形成。明确只要源文档的请求可省略 Word并说明缺项。
- 增加 design-handoff.json 轻量交接：范围、任务/需求、设计类型、版本、源文件与 Word 路径/摘要、检查、评审依据和未决事项。
- design-delivery 直接读取交接或从已有真实文件补齐资料，不再要求虚设成果包/交付任务，也不生成或重排 Word。
- 单任务仅处理对应成果与字段；多份交付按选定成果列表处理。
- 评审依据绑定当前文件；缺项退回设计补齐，明确无需评审的项目沿用实际依据。
- 平台交付核对实际目标/字段/格式，回读字段与附件；同版接续先核查已成功动作。

主文件：dev-design 56 行，design-delivery 59 行（原交付文件 360 行）。

## 已完成的实际行为评测

独立执行 Agent 在新建隔离目录，从冻结需求和业务源码开始，实际使用两份修复后 Skill。
案例：单一详细设计任务，报告查询加入租户隔离的 10 秒缓存。先产出源文档与 Word、检查并保存交接，记录设计结束检查点，再交付本机模拟平台，最后同版本再次调用交付。

结果：12/12 项确定性检查通过，无跳过。检查实际 DOCX 内容、交接路径及摘要、设计结束文件快照、字段范围、实施摘要、上传附件身份、重复操作次数及交付报告；冻结源码和模拟平台工具保持逐字节不变。

平台结果：design_description 更新一次，附件上传一次，附件数 1；第二次只有查询及下载核对。其他设计字段原值不变。上传/下载与设计阶段 Word SHA-256 一致。

证据：independent-grading.json、independent-artifacts/docs/design/design-handoff.json、independent-artifacts/mock-platform/design-checkpoint.json、independent-artifacts/docs/design/delivery/operations-{1,2}.json。

## 验证范围与限制

- 可视检查为真实 DOCX 经 Quick Look 导出的完整 HTML 流式预览，再以 WebKit 全文截图检查；不证明 Word 原生分页、页眉页脚或打印效果。详见 independent-artifacts/docs/design/visual-check.md。
- 本次只有单任务显式调用案例，未覆盖自动触发、多成果合并、人工评审拒绝、版本冲突或所有失败恢复分支。
- 模拟平台验证不能替代真实平台权限、长度限制、附件转换和并发行为验收。
- 未实施测试案例中的缓存代码，未执行业务测试。

## CLI 配对评测尝试

使用 agent-skill-eval 0.7.0，Codex CLI 0.167.0，固定 gpt-6.1-sol/high 比较旧版和新版。两版都在任务中途因帐号用量限制退出，不能使用其 1/12 自动分数推断 Skill 质量；零 Token 字段也不是零消耗。Claude Code 备用探测未及时返回，已停止。

初始夹具路径展开错误的运行已排除。评分器先修正原有未跟踪夹具被 file_unchanged 误判的问题，改以冻结文件 SHA-256 对照；独立执行评分时再修正 macOS /tmp 与 /private/tmp 路径规范化问题。上述均为评分基础设施修正，未放宽任务成功条件。

因此本轮结论是“修复后单案例实际串联验证通过”，不是“旧版/新版配对收益已证明”。

## 静态检查

Claude Code frontmatter YAML、参考文件相对链接、空白检查通过。通用 skill-creator quick_validate.py 不支持 Claude Code 的 argument-hint，故未将其结果作为本格式的有效判定；保留官方支持字段。评测所用 Skill 快照与最终源文件逐字节核对一致。

原始版本快照见 baseline/，修复差异见 changes.diff，文件摘要见 versions.json。未提交或推送。
