# Aegis Platform

Aegis Platform 是一套给普通开发人员使用的 Claude Code + Cursor 专家开发环境。

目标不是让开发人员学习 Claude，而是把专家使用 Claude 的方法沉淀到 `workflows`、`skills`、`rules`、`hooks`、`agents` 里。开发人员只需要表达任务意图，环境负责把 Claude 约束在端到端开发流程中。

## 核心思想

详见 [Aegis 设计原则](PRINCIPLES.md)。一句话概括：Claude Code 负责执行、探索、验证、整理；开发人员负责目标、边界、验收和最终判断。

这套系统不是“神奇提示词集合”，而是一套 Claude 可接受的开发环境资产：入口清晰、流程固定、专家能力内置、风险有闸门、结果可验证、过程可复盘。

## 开发人员怎么用

先看 [Aegis 快速开始](QUICKSTART.md)。常用说法只有两类：

```text
开发我的今日待办
按 do-task 流程处理 RW-xxxxx
```

开发人员不需要理解每个 Agent、Skill 或 Hook 的细节。

## 输出开发环境

| 资产 | 作用 | 给普通开发人员带来的能力 |
| --- | --- | --- |
| `workflows/` | 任务入口和端到端流程 | 不懂 Claude 命令也能按固定流程推进任务 |
| `skills/` | 可调用能力包 | 自动拉任务、拆计划、回填任务单、规范提交 |
| `agents/` | 专家审查角色 | 获得代码质量、安全、性能、架构等专家反馈 |
| `rules/` | 持续约束 | 让 Claude 始终遵守项目边界和编码规则 |
| `hooks/` | 安全护栏 | 阻止危险命令、提醒提交/写文件风险、恢复上下文 |
| `.aegis/` | 运行记录 | 保留任务阶段、确认项、验证结果和风险 |

## 端到端任务流

```text
/do-today [focus]
-> 拉取 dev-hub 待办
-> 推荐候选任务
-> 用户确认任务编号
-> /do-task <task_id>
-> 获取任务详情
-> 需求清晰度检查
-> 分解并确认计划
-> 执行开发
-> 验证和 sensors
-> 专家审查
-> 回填任务单
-> 完成报告
-> 用户明确要求才提交代码
```

## 当前阶段边界

- 优先完善 `workflows`、`skills`、`rules`、`hooks`、`agents` 这套 Claude/Cursor 可接受的环境资产。
- 不恢复已丢弃的 `bin/aegis`、`scripts/`、`SCHEMA.md`。
- 不新增外部 Task Engine 来替代 Claude 的执行方式。
- 不让 Claude 跳过任务确认、需求假设确认、计划确认、风险判断和提交确认。

## 维护者同步

修改 `workflows/`、`skills/`、`agents/`、`rules/`、`hooks/` 或 `settings.json` 后，运行：

```bash
python3 .aegis/sync.py
python3 .aegis/doctor.py
```

这会把源资产同步到 Claude/Cursor 运行时目录：

- `.claude/commands/`
- `.claude/agents/`
- `.claude/skills/`
- `.claude/settings.json`
- `.cursor/rules/`

