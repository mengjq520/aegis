# 项目与 Version 自动发现（2026-08-12 实测）

分解/建单前必须先自动解析 **所属项目** 和 **修改 Version**，只有解析失败或多候选时才问用户。顺序固定：**先项目，后 Version**。

## 1. 所属项目（project_no）

> **关键区分**：`imple_project` 是需求管理侧的"实施项目"标识，**不一定等于效能 `create_task` 接受的 `project_no`**（实测 `202608101462`：`imple_project=2025121054`，正确 `project_no=2025120147`）。获取候选值后必须验证，不能直接当 `project_no` 用。

从需求记录按优先级取，**每步取到候选值后立即验证**：

| 优先级 | 来源                         | 说明                                                             |
| ------ | ---------------------------- | ---------------------------------------------------------------- |
| 1      | 同需求已有任务的 `projectNo` | `get_task_list(reqNum=<story_num>)`，任务上的 projectNo 已验证过 |
| 2      | `imple_project`              | 需求上的实施项目，**仅作候选，必须验证**                         |
| 3      | `project_no`                 | 需求原属项目编号，**仅作候选，必须验证**                         |

**验证方法**：拿到候选 `project_no` 后，用 `get_task_list(projectNoList=[candidate], pageNum=1, pageSize=1)` 验证。返回 code=200 且无报错即有效；返回"项目不存在"或"权限不足"则丢弃，继续下一优先级。

- 唯一有效 → 自动选定，写入状态回报。
- 2+ 个候选都有效 → 展示清单（含 `projectName` 若可查），返回 `PROJECT_AMBIGUOUS` 让用户选。
- 全空或全部无效 → 返回 `PROJECT_AMBIGUOUS` 并询问用户。

## 2. 修改 Version（version_no）

**必须在 project_no 确定之后**再查。按优先级：

| 优先级 | 来源                                    | 方法                                   |
| ------ | --------------------------------------- | -------------------------------------- |
| 1      | `story_version_list` / `story_versions` | 需求已挂 Version，直接取；多个让用户选 |
| 2      | 同项目进行中任务的 Version              | 见下方查询                             |
| 3      | 同子系统活跃 Version                    | 项目尚无任务时的兜底                   |
| 4      | `product_ver_name` / `promise_version`  | 需求字段兜底                           |

### 2.1 同项目进行中任务（主路径）

```
get_task_list(
  tproductId=<product_no>,
  projectNoList=[<project_no>],
  pageNum=1,
  pageSize=60
)
```

从返回任务中：

- 只保留进行中状态：`modifyStatus` ∈ {0, 1, 4, 8}（待启动/进行中/开发中/待集成）
- 收集 `versionNO`，统计出现次数
- 取出现次数最多的；并列时取对应任务 `modifyDate` 最晚的那个

将结果写入状态回报，标注来源「同项目进行中任务」。

### 2.2 项目尚无任务（兜底）

当 2.1 返回 `total=0` 或无进行中 Version 时：

```
get_task_list(
  tproductId=<product_no>,
  versionNo=<sub_system_names>,   # 如 XBRL6.0，模糊匹配
  versionNoQueryType=false,
  pageNum=1,
  pageSize=60
)
```

- 优先保留 `versionNO` 包含 `sub_system_names` 的任务
- 若有同 `customer_name` 的进行中任务，其 Version 权重 +1
- 仍取频次最高 / modifyDate 最晚

将结果写入状态回报，标注来源「同子系统活跃 Version（项目暂无任务）」。

### 2.3 多 Version 候选

2+ 个 Version 频次接近（最高与次高差距 ≤1 且均属进行中）→ 展示候选表（Version / 任务数 / 最近 modifyDate / 来源），返回 `VERSION_AMBIGUOUS` 让用户确认。

## 3. 用户确认顺序

自动发现完成后，**只需用户确认**：

1. 任务拆分方案（维度/工时/依赖）
2. 处理人 / 负责人（`assignee_id` / `task_response_id`）

**不要**把「请提供 Version」「请提供项目」放在最前面——项目与 Version 应已在状态回报中自动展示；仅 `PROJECT_AMBIGUOUS` / `VERSION_AMBIGUOUS` 时才向用户索要。

## 实测样例

需求 `202608101462`：`imple_project=2025121054` 验证失败；有效 `project_no=2025120147`。`story_version_list` 已挂 `XBRL6.0V202503.00.002M2`（优先级 1 直接取）。
