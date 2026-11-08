---
name: decompose-story
type: skill
description: >
  效能平台工作项专用 Skill：按编号形态进需求/任务分支，再按平台状态加载不同 references 执行。
  触发：效能需求编号、任务编号 T…、待启动、需求设计/详细设计/开发、任务分发、填写处理意见。
  仅给编号时也 MUST 触发。待办列表走 dev-inbox；只要详情/计划、不做状态流转时走 dev-clarify。
version: 2.9.2
status: stable
responsibility: 处理效能平台上的需求与任务工作项（按状态分流：受理、分解建单、启动与模式 A/B）
targets: [claude]
tier: extension
risk: medium
triggers:
  - 需求分解
  - 拆分需求
  - 分解需求
  - 需求拆解
  - 拆任务
  - 需求拆任务
  - 任务安排
  - 下发任务
  - 创建效能任务
  - 批量创建任务
  - WBS
  - story decompose
  - story breakdown
  - 需求编号
  - 效能需求编号
  - 填写处理意见
  - 任务分发
  - 待启动
  - start_task
  - 需求设计
  - 详细设计
dependencies:
  mcp:
    - dev-hub
  skills:
    # 到达该阶段才加载，开场禁止预读
    - dev-clarify
    - dev-backfill
inputs:
  - name: story_num
    required: false
    description: 需求单编号（纯数字）；与 task_id 至少其一
  - name: task_id
    required: false
    description: 任务编号 T…；与 story_num 至少其一
  - name: product_no
    required: false
    description: 产品编号；缺省按 task-query / project-version-discovery 发现
outputs:
  - name: created_tasks
    format: both
    description: 受理意见、建单结果、或任务模式闭环状态
boundaries:
  - 状态先行：先查并回报 status/modifyStatus，再加载对应 references；禁止跳过状态
  - 主会话加载本 Skill；不经子 Agent；不另建 task-dispatch Skill
  - 需求/任务均在本 Skill；禁止因描述关键词转交实施类 Skill
  - 待办列表转交 `dev-inbox`；仅要详情/计划且不做 G0–G5 时转交 `dev-clarify`
  - 模式 A 产出设计方案，禁止以生成 Excel/代码冒充设计完成
  - 用户确认前不得 create_task / start_task（G0）/ 回填（G5）
failure_codes:
  - code: MISSING_INPUT
    meaning: story_num 与 task_id 皆缺失（待办列表走 dev-inbox /do-today）
  - code: MCP_UNAVAILABLE
    meaning: dev-hub MCP 不可用
  - code: TASK_NOT_FOUND
    meaning: 任务在已试产品线下查无
  - code: STORY_NOT_FOUND
    meaning: 需求不存在或无权
  - code: STORY_CONTEXT_INSUFFICIENT
    meaning: 需求背景或描述不足
  - code: PRODUCT_AMBIGUOUS
    meaning: 产品线无法唯一确定
  - code: VERSION_AMBIGUOUS
    meaning: 版本不唯一
  - code: PROJECT_AMBIGUOUS
    meaning: 项目不唯一
  - code: FINISH_DATE_UNRESOLVED
    meaning: 完成时间无法解析
  - code: STORY_STAGE_UNEXPECTED
    meaning: 需求阶段不可建单
  - code: DESIGN_MISSING
    meaning: 开发模式缺设计方案
  - code: USER_REJECTED
    meaning: 用户取消
  - code: CREATE_FAILED
    meaning: create_task 被拒绝
gates:
  - user-confirm
tags: [dev-hub, planning, task-management, design, develop]
updated: 2026-11-08
---

# 效能工作项（状态驱动 · references 分流）

**执行主体：** 主会话加载本 Skill。禁止另开 Skill「以防万一」。

**本轮最小加载（硬停）：** 只读当前阶段文件，读完立刻 MCP/提问，禁止把 references 当百科预读。

| 本轮要做什么                | 只允许再读                                      | 禁止                                                                                                                                |
| --------------------------- | ----------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| `T…` 查状态 / G0 启动或续做 | `task-query.md` → `task-status.md` → `gates.md` | 六类框架、`design-proposal`、`task-modes`、`dev-clarify`、`dev-backfill`、`do-task.yml`、`execution-architecture`、任何实施类 Skill |
| 用户已确认启动且要定模式    | 再加 `task-modes.md`                            | 同上其余                                                                                                                            |
| 需求受理 / 分解             | 只读 `story-status` + 该状态对应的那一份        | 任务 references、实施类 Skill                                                                                                       |

**职责：** 本 Skill 独自完成需求/任务状态流转。Workflow 只在需要**其他 Skill** 时编排，禁止再声明 G0–G5 或受理/分解步骤。闸门文案在 `gates.md`，改 Slash 入口才读 `execution-architecture.md`。

## 总原则

1. **编号定分支** → 2. **状态定指令** → 3. **按表加载 references（不在本文件复制状态/模式表）** → 4. **一步一确认**  
   禁止：跳过状态；描述语义改 Skill；另建效能编排 Skill。

## Rationalizations（禁止）

| 借口                          | 正确做法                                      |
| ----------------------------- | --------------------------------------------- |
| 只调 get_task_info 就当待启动 | `task-query.md` 补 `get_task_list`            |
| 标题/类型是「开发」就当开发中 | 状态只看 list 的 `modifyStatus`；类型走模式 B |
| 固定第一个 devProduct         | 遍历产品线直至命中                            |
| 需求设计直接出 Excel          | 模式 A 只写设计方案（`task-modes.md`）        |
| 待处理直接建单                | `story-handling-opinion.md`，禁止 create_task |
| 启动后直接多题 P1             | 先 `task-status` → 再 `task-modes`            |

---

## 阶段 A：编号形态

| 形态               | 分支     | 第一步                                                      |
| ------------------ | -------- | ----------------------------------------------------------- |
| 12 位 / `#`+数字   | **需求** | `get_story_list` → `references/story-status.md`             |
| `T…` / `T…-N`      | **任务** | `task-query.md` → `task-status.md`                          |
| 无编号 + 今日/待办 | **待办** | 转交 `dev-inbox`（唯一入口 `/do-today`），本 Skill 不拉列表 |
| 皆无               | —        | `MISSING_INPUT`                                             |

---

## 分支 · 需求

```
get_story_list → 状态回报（编号/产品线/status；示例 `#202608101462`）
→ 只读 story-status.md「加载 references」列并执行
```

硬规则（状态表未写的）：

- **受理**：`req_back_ground`+`description` → 处理意见；沟通默认现场沟通；**禁止 create_task**（`references/story-handling-opinion.md`）
- **分解（35 待排期）/ 安排**：`references/project-version-discovery.md` + 六类框架；确认后 `create_task`；`story_version_list` 为空 → 停下「需手工排期」（`references/task-creation.md`）
- **拆分先算矩阵**：不得直接套用默认值建单。必须先按 `references/task-creation.md` §2.1 决策表判定「版本数 × 仓库数 × 模块数 × 是否含 DDL 脚本 × 是否含调度」，产出任务矩阵和张数推导，在「分解建单」闸门展示并取得确认；矩阵未确认禁止 `create_task`
- **建单前必扫设计方案**：方案含 **DDL**（建表/改表/加字段/改索引约束）或**数据字典变更**（TP_DATADICT 标准字典、ares 元数据 stdfield）→ 除常规任务外**必须额外建 1 张 `「ares」` 前缀任务**，且**只建在需求绑定版本中版本号最大的那个**上（`references/task-creation.md` §6）
- 禁止因描述含 Apollo 转交 `apollo-config-extractor`

---

## 分支 · 任务

```
task-query.md → 状态回报 → task-status.md
→ G0（gates.md）→ G1 start_task（待启动必须；进行中跳过）
→ task-modes.md 判定模式 A / 模式 B → G2
→（A）G3 → G4 方案（`references/design-proposal.md` + `template/design-proposal.md`）→ G5 回填
→（B）G2 后交 do-task.yml（编码/验证/审查）；回填仍走 G5 / dev-backfill
```

**设计 1 : N 开发建单**（同一 Version 的「详细设计」+ N 张「开发」）：固定顺序为「创建设计单 → 回填方案 → 启动设计单 → 创建 N 张开发单 → 完成设计单 → 启动开发单 → 开发 → 验证 → 回填开发单 → 完成开发单」；**每张开发单创建时必须传 `pre_task_number=同版本设计单号` 并逐张回读校验**；一张设计单允许被多张开发单引用（已实测），禁止为了「一对一」而拆多张设计单；平台「需要设计」「设计开发严格匹配」两类拦截与报错原文见 `references/task-creation.md` §7，禁止跳过或换参数硬试。

未回报 `modifyStatus` 不得进入 G2。选项只在 `references/gates.md`。

多 Skill 时才走 Workflow：模式 A 插入调研/grilling 用 `design-task.yml`；模式 B 落地用 `do-task.yml`。待办列表永不走本 Skill。Slash 入口只有 `/dev-hub`。

---

## 加载索引（按需，勿预读全部）

| 何时           | 文件                                                            |
| -------------- | --------------------------------------------------------------- |
| 架构 / Slash   | `references/execution-architecture.md`                          |
| 需求任意       | `references/story-status.md`                                    |
| 需求·受理      | `references/story-handling-opinion.md`                          |
| 需求·分解/安排 | `references/project-version-discovery.md` + 六类框架            |
| 需求·建单      | `references/task-creation.md`                                   |
| 任务任意       | `references/task-query.md` → `references/task-status.md`        |
| 任务·类型      | `references/task-modes.md`                                      |
| 闸门文案       | `references/gates.md`                                           |
| 模式 A 写方案  | `references/design-proposal.md` + `template/design-proposal.md` |

六类分解：`functional-development` / `deployment-implementation` / `data-migration` / `compliance-retrofit` / `platform-integration` / `fault-troubleshooting`。
