# Aegis 维护边界

每次新增、修改或评审 Aegis 技能前，先对照 [backnotprop/pstack 的 skills 主分支](https://github.com/backnotprop/pstack/tree/main/skills)。从 `poteto-mode/SKILL.md` 确认触发条件，按任务查阅对应的 playbook、工作流技能和原则原文。涉及帮助入口时对照 `poteto-help/SKILL.md`。

以 Aegis 自有扩展为主。继承的通用清单（22 份）和 24 条上游原则保持原样；`aegis-mode` 路由与 `aegis-help` 允许为接入扩展做最小必要修改（索引分组、扩展清单说明、断链修复），修改须在 SYNC-LOG.md 记录。上游变化只供参考，不自动同步。交付前对照改动前的工作区，确认未记录的继承内容没有变化。

自有扩展按职责组织。清单写顺序、分支和完成条件，工作流技能完成一项可独立执行的任务，原则说明如何判断。已有能力按路径引用，按需读取原文。删除重复指令，避免把整套流程写入一个技能。

沿用仓库已有的顶层目录。新增能力和配套脚本归入对应 Skill，禁止新增顶层目录。

## 历史对照基线

现有路由基线来自 [cursor/plugins 的 pstack](https://github.com/cursor/plugins/tree/main/pstack) 0.15.51 安装包的 `skills/poteto-mode/SKILL.md`。SYNC-LOG.md 保留历史镜像记录，不能据此推断全部叶子文件已同步。

| 对照项 | 本项目的处理 |
| --- | --- |
| 任务识别、待办、通用工程触发、无匹配时的 figure-it-out | 保留原路由顺序与意图，名称改为 aegis，正文中文化 |
| 24 条原则、22 项步骤清单 | 名称集合逐项对应，见根目录 aegis-alignment.json。阻塞边界并入通用的人工确认原则 |
| 子代理、模型、外部动作 | Claude Code 项目级代理名，按需读 delegation.md，外部动作受当前授权限制 |
| 启动与工具 | SessionStart 引导基础入口，允许模型加载路由。浏览器、终端和提交前检查采用项目已有能力 |
| 领域扩展 | 唯一入口为 `/aegis-mode`。22 份原有通用清单保持不变，5 份领域清单与其平铺。入口只列可选清单名称，不按任务号、类型或阶段硬编码业务路由。单项能力按 Skill 描述自主发现，复合目标按需选择清单。领域原则索引（6 条）在路由「领域」分组，上下文参考只保留动作回执与证据标签，具体操作及契约归所属技能。本地只读取证按需使用原生 `Explore` |

更新自有清单后在 skills/aegis-mode/scripts 执行 `bun run check:framework` 和 `bun run check:skills`，并运行工作流中的回归检查。
