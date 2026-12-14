# aegis 核心设计对齐记录

## 对齐基线

- 上游项目：backnotprop/pstack
- 上游设计入口：`poteto-mode`
- 本框架入口：`aegis-mode`
- 对齐清单：本目录的 `aegis-alignment.json`
- 维护原则：吸收工程方法与验证机制，不复制宿主专属配置，不覆盖 Aegis 的业务治理边界。

## 第一性原理映射

| poteto 的根本问题 | Aegis 中的承载位置 | 应保持的不变量 |
|---|---|---|
| 如何让每次复杂任务都遵循同一工程方法 | `skills/aegis-mode/SKILL.md` | 主模式负责路由，叶子技能负责具体规则 |
| 如何减少无效代码与无效抽象 | `principle-laziness-protocol`、`principle-subtract-before-you-add` | 先删减，再构建；以最小正确改动为目标 |
| 如何避免错误的数据形状固化 | `principle-foundational-thinking`、`architect`、`arena` | 先确定数据形状、所有权和边界，再实现 |
| 如何安全并行 | `swarm`、`arena`、`principle-separate-before-serializing-shared-state` | 并行写入必须隔离工作区和产物 |
| 如何证明结果真实有效 | `tdd`、`principle-prove-it-works`、验证技能 | 验证真实行为与真实产物，不以自述或编译通过代替 |
| 如何把重复经验沉淀为机制 | `correct`、`reflect`、`principle-encode-lessons-in-structure` | 重复规则优先转成脚本、检查器、类型或 CI |
| 如何处理金融研发任务的业务约束 | Dev Hub 专属原则与 playbook | 任务锚点、权威来源、审批、回读和证据门禁优先 |

## 明确保留的 Aegis 差异

Aegis 并非 poteto 的简单镜像。Dev Hub 的任务身份、版本、阶段、需求范围、交付记录和平台写回具有业务约束，必须由 Aegis 专属规则治理。业务平台写入保留原有核验边界；外部节点授权决定实际执行范围，不重复编排。

- 通用工程方法由 aegis 对应原则和 playbook 提供。
- Dev Hub 任务流由 Aegis 专属 playbook 提供。
- 子代理不能代替主代理执行 Dev Hub 写操作。
- 任何状态写回都必须有可追溯证据，并在能力允许时回读确认。
- 宿主差异必须通过 Harness 适配，不把某一模型厂商、IDE 或 MCP 参数写成普遍前提。
- 入口方式与上游不同。上游路由设置 `disable-model-invocation: true` 并依赖手动斜杠调用，Aegis 去掉该限制并通过 `UserPromptSubmit` hook（`hooks/route.py`）自动注入路由提示，触发判定条件仍只保留在 `skills/aegis-mode/SKILL.md` 的「适用范围」一处。

## 完整性验证

在 `skills/aegis-mode/scripts` 目录执行：

```bash
bun run check:framework
```

检查器验证上游 24 条原则、Aegis 扩展原则、22 个通用 playbook、3 个 Dev Hub playbook、门禁脚本（`scripts/gate/`），以及主模式中引用的原则叶子文件是否存在。新增、删除或重命名技能时，必须同步更新清单并运行检查。

## 同步策略

不要定期覆盖式同步上游文件。每次上游更新时：

1. 比较上游原则、playbook 的语义变化，而不只比较文件名或行数。
2. 将改动分类为通用工程改进、宿主适配变化、Aegis 业务规则变化。
3. 通用工程改进经评估后吸收；宿主专属内容经适配后吸收；业务治理规则不得被上游覆盖。
4. 运行完整性检查和相关行为测试，记录上游提交 SHA、Aegis 基线 SHA、采纳与拒绝的变化及理由。
