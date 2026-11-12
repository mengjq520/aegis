# 项目与 Version 自动发现（2026-08-12 实测）

分解/建单前必须先自动解析 **所属项目** 和 **修改 Version**，只有解析失败或多候选时才问用户。顺序固定：**先项目，后 Version**。

## 1. 所属项目（project_no）

> **关键区分**：`imple_project` 是需求管理侧的"实施项目"标识，**不一定等于效能 `create_task` 接受的 `project_no`**（实测 `202608101462`：`imple_project=2025121054`，正确 `project_no=2025120147`）。获取候选值后必须验证，不能直接当 `project_no` 用。

从需求记录按优先级取，**每步取到候选值后立即验证**：

| 优先级 | 来源                         | 说明                                                             |
| ------ | ---------------------------- | ---------------------------------------------------------------- |
| 1      | 同需求已有任务的 `project_no` | `get_task_list(tproduct_id=<product_no>, req_num=<story_num>)`，任务上的 project_no 已验证过 |
| 2      | `imple_project`              | 需求上的实施项目，**仅作候选，必须验证**                         |
| 3      | `project_no`                 | 需求原属项目编号，**仅作候选，必须验证**                         |

**验证方法**：`get_task_list` 的 `projectNoList` / `project_no` / `reqNum` 参数会被**静默忽略**并返回全量（实测 total 达数万），不能用来验证项目。可用的过滤参数只有 `tproduct_id`、`req_num`、`version_no`。

- 直接进入 §1.1，用 Version 反查项目：唯一即自动选定，写入状态回报。
- 0 个或多个 → 返回 `PROJECT_AMBIGUOUS`。

### 1.1 Version → 项目唯一配对（优先于人工选择）

`story_version_list` 有多项、或 `project_number` 为逗号分隔多值时，逐 Version 自动配对，不询问用户：

```
get_task_list(tproduct_id=<product_no>, version_no=<version>, pageNum=1, pageSize=60)
```

- 取返回任务的 distinct `project_no`。
- 恰好 1 个 → 该 Version 即属该项目。
- 0 个或多个 → 才返回 `PROJECT_AMBIGUOUS`。

实测（2026-11-12，`CP-S001373-6.5`，需求 `202610200625`）：`ISMS6.5V202601.00.011` 34/34 属 `2025120048`；`ISMS6.5V202601.10.000` 60/60 属 `2026080094`。逐 Version 配对后各自唯一，无需用户选择。

禁止用 `project_name` 的文字（「维保」「Release」「主版本」等）推断 Version 性质、需求范围或任务拆分。项目名是口语化命名，不属于需求分析依据；需求挂几个 Version 就按几个交付组合建单；设计单数量按 Version 计，口径见 `design-type.md`。

## 2. 修改 Version（version_no）

**必须在 project_no 确定之后**再查。按优先级：

| 优先级 | 来源                                    | 方法                                   |
| ------ | --------------------------------------- | -------------------------------------- |
| 1      | `story_version_list` / `story_versions` | 需求已挂 Version，直接取；多个按 §1.1 逐 Version 配对 |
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

## 3. 自动决定顺序

自动发现完成后，**项目、Version、拆分维度、工时、负责人全部自动确定并写入任务清单，不再逐项询问，也不再等待确认**。输出完整清单后直接批量建单；用户事后要求调整时再改具体字段。

负责人按 §3.3 反查（`task_designer_name` → 同产品线任务 `task_assigner_no`）；反查不到同名任务才问用户。

**不要**把「请提供 Version」「请提供项目」放在最前面——项目与 Version 应已在状态回报中自动展示；仅 `PROJECT_AMBIGUOUS` / `VERSION_AMBIGUOUS` 时才向用户索要。

## 实测样例

需求 `202608101462`：`imple_project=2025121054` 验证失败；有效 `project_no=2025120147`。`story_version_list` 已挂 `XBRL6.0V202503.00.002M2`（优先级 1 直接取）。
