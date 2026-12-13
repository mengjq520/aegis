# Aegis 基础层同步

仅开放 /aegis-mode。项目 settings.json 的 skillOverrides 关闭内部技能独立调用，主路由按路径读取正文。沿用仓库已有的顶层目录。新增能力和配套脚本归入对应 Skill，禁止新增顶层目录。

本次对照 [cursor/plugins 的 pstack](https://github.com/cursor/plugins/tree/main/pstack) 0.15.51 安装包的 `skills/poteto-mode/SKILL.md`。版本号标识路由对照基线。SYNC-LOG.md 保留历史镜像记录，不能据此推断全部叶子文件已同步。

| 对照项 | 本项目的处理 |
| --- | --- |
| 任务识别、待办、通用工程触发、无匹配时的 figure-it-out | 保留原路由顺序与意图，名称改为 aegis，正文中文化 |
| 24 条原则、22 项步骤清单 | 名称集合逐项对应，见根目录 aegis-alignment.json。阻塞边界并入通用的人工确认原则 |
| 子代理、模型、外部动作 | Claude Code 项目级代理名，按需读 delegation.md，外部动作受当前授权限制 |
| 启动与工具 | SessionStart 引导基础入口，允许模型加载路由。浏览器、终端和提交前检查采用项目已有能力 |
| 领域扩展 | 唯一入口为 `/aegis-mode`。全部 29 份清单平铺于 `playbooks/`，执行契约和原则索引按需从 `references/` 读取，本地只读取证按需使用原生 `Explore` |

更新时先固定上游版本，比较触发条件、步骤顺序、退出条件与委派默认值。逐项核验改动涉及的叶子，避免全仓替换项目名。只把通用变化吸收到基础层。更新清单后在 skills/aegis-mode/scripts 执行 `bun run check:framework` 和 `bun run check:skills`，并运行工作流中的回归检查。
