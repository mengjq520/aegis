# 建单字段映射、排期前置与默认假设（2026-08-13 实测）

需求分解/安排确定后 `create_task` 建单。本文件记录平台字段格式坑 + 排期前置闸门 + 默认假设，减少重复询问。

## 1. create_task 字段映射（平台实际接受值）

| 参数                               | 接受值                 | 踩坑                                              |
| ---------------------------------- | ---------------------- | ------------------------------------------------- |
| `priority_name`                    | 中文：`紧急/高/中/低`  | 传数字码 `2` → 报「优先级名称不合法」             |
| `efficiency_type_name`             | 中文名称（字典名称列） | 传 code 键（如 `code`）→ 报「提效方式名称不合法」 |
| `task_type`                        | 数字码（`2`=开发 等）  | 见 create_task 字典，勿传中文                     |
| `project_no`                       | 效能 `project_no`      | **非** `imple_project`（见 version 发现）         |
| `version_no`                       | sprint versionNO       | 见 `project-version-discovery.md`                 |
| `estimate_finish_time`             | `yyyy-MM-dd HH:mm:ss`  | schema 未标必填，实际必填；缺报「要求完成时间不能为空!」 |
| `assignee_id` / `task_response_id` | 域账号                 | 按 §3.3 反查确定，不再逐单询问                    |
| `task_description`                 | 任务模式（开发单）     | 禁止出现「设计方案」字样/引用设计单，直接描述开发内容（见 `task-modes.md` §3） |

**查询参数（2026-11-12 实测修正）**：

- 生效：`tproduct_id`、`req_num`、`version_no`、`task_nums`（精确，逗号分隔）、`project_no_list`（数组）、`modify_status`、`create_time_start/end`。
- 无效：驼峰写法 `tproductId`、`reqNum`、`pageNum`、`pageSize`、`project_no` 会被静默忽略。
- 分页参数是 `page_num` / `page_size`（不是 `pageNum` / `pageSize`）。
- 结果过大时用 `version_no` / `req_num` / `task_nums` 收窄，或落盘后过滤。

任务名称与 `task_description` 只用需求事实（需求名、Version、功能范围）描述；禁止把 `project_name` 里的口语化字样（「维保线」「主版本线」等）写进标题、描述或拆分理由。

### 1.1 任务命名规则

- **任务名称禁止拼接 Version、项目名、需求编号**；Version 只通过 `version_no` 字段体现，项目只通过 `project_no` 体现。
- 设计单：`「<设计类型>」<需求名或模块名>`，例如 `「概要设计」AI大模型标准模块`。
- 开发单：`「开发」<本次功能点>`，例如 `「开发」合同解析能力`。
- 同一需求挂多个 Version 时，靠功能点区分任务，不靠 Version 后缀；多个 Version 会产生同名任务，属正常现象。

### 1.2 建单后必须回查（硬性）

`create_task` 返回 `code=200` + `task_number` **不代表已落库**。2026-11-12 实测：同一批 8 次 `create_task` 全部返回 200 和任务号，随后 `update_task_info` 逐单报「任务不存在」；稍后用同名重建才真实存在。

- 每批建完，用 `update_task_info(task_nums=<新任务号>)`（不带其他字段）或 `get_task_info(task_number=...)` 逐单回查。
- 返回「任务不存在」→ 该单作废，记录任务号，用同一 payload 重试一次；仍失败则停止并回报。
- 只有回查通过的单才能写进交付报告；禁止把 `create_task` 的 200 当作建单成功。
- 回查通过后核对：`name` 无 Version、`task_type`、`version_info.version_no`、`estimate_workload`、`estimate_finish_time`、`assignee_name`、开发单的 `design_task_numbers`。
- 核对通过后按 `ai-flow-bind.md` 为该任务绑定 AI 工作流。绑定失败不撤单。

### 1.3 application_name 精确匹配

- `application_name` 必须是平台登记过的名称，精确匹配；代码仓的 `appType`（如 `isms6-gtht-agent`）、`appName`（如 `isms6-galaxyseek-ai`）**不一定**等于平台应用名。
- 被拒（`所属应用不存在（精确匹配未命中）`）时最多试 2 个候选，不再猜；留空并把应用线写进 `task_description`，同时向用户要平台应用名。
- 没有平台应用清单查询工具时，禁止凭仓库目录名臆造。

## 2. 排期前置闸门（create_task 前必查）

需求 `status=35 待排期` 且 `story_version_list` 为空 → **必须先排期**，否则 create_task 报：

```
需求X未关联任务的所属项目
需求X未关联任务的修改version
```

- 排期无 MCP 接口，需在效能平台需求界面**手工**挂「项目 + sprint/version」。
- 对照：已排期需求（如 `202608101462`）`story_version_list` 非空、`status=23 设计中`，可直接建单。
- 空则停下回报「需排期」，不要反复试 create_task。

## 3. 默认假设（分解/建单时自动套用，不再问）

按需求类型区分，先判定后套用，无需逐项确认：

### 3.1 功能开发类（工具应用开发 / 新功能 / 页面 / 接口 / 业务流程）

| 项       | 默认值                        | 说明                                                             |
| -------- | ----------------------------- | ---------------------------------------------------------------- |
| 拆分粒度 | 每 Version `1 设计 + N 开发` | 开发任务基于同 Version 设计任务的 `design_description`（设计方案）落地 |
| 设计类型 | 仅待分解时按 `design-type.md` 识别一项 | `create_task.task_type`：架构设计 106、概要设计 102、详细设计 103 |
| 优先级   | `高`                          | 客户现场需求默认高优先级                                         |
| 提效方式 | `AIGC-设计出码【其他工具】`   | 平台 code=`aigcDesignOtherTools`；`efficiency_type_name` 传中文名称 |
| 要求完成时间 | 需求 `promise_date` + `18:00:00` | 平台必填；设计单与开发单同值，禁止为设计单另编更早日期 |

**不建「验证/测试」任务**：验证是**开发任务完成后、git 提交前**做的动作（跑测试 / 验证功能），属开发任务流程内的步骤，不在需求分解阶段建「集成测试(304) / 用例设计(303)」等独立测试单。

### 3.2 配置模板化 / 部署实施类轻量需求（本仓库 XBRL6.0 平安银行系列）

| 项       | 默认值                                 | 说明                                                                |
| -------- | -------------------------------------- | ------------------------------------------------------------------- |
| 拆分粒度 | `1 开发`（0.5~1 人天）                 | 验证是开发完成后、git 提交前的动作，不单独建单                     |
| 优先级   | `高`                                   | 客户现场需求默认高优先级                                            |
| 提效方式 | `AIGC-设计出码【其他工具】`            | 平台 code=`aigcDesignOtherTools`；`efficiency_type_name` 传中文名称 |

### 3.3 负责人

取需求 `task_designer_name`，在同产品线任务里按 `task_assigner_name` 精确匹配，取其 `task_assigner_no` 作为 `assignee_id` / `task_response_id`（实测 孟俊全 → `mengjq`）。反查不到同名任务时才询问用户，不臆断。

仅当拆分粒度、优先级与默认不符时才自动套用。
