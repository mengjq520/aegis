---
name: task-completion
type: skill
description: >
  用户明确要求完成效能任务、填报工时并创建关联开发任务时执行。
  三步都由本目录脚本调用 MCP。任务回填走 dev-workitem mode=backfill，不由本 Skill 处理。
  触发：task-completion、填报工时并完成、创建关联开发任务。
version: 1.6.3
status: stable
responsibility: 完成效能任务、登记工时并创建关联开发任务
tier: extension
risk: high
triggers:
  - task-completion
  - 填报工时并完成
  - 创建关联开发任务
inputs:
  - name: task_no
    required: true
    description: 要完成的设计任务编号
outputs:
  - name: completion_result
    format: markdown
    description: 三步脚本的退出码、平台回读和成功或 PARTIAL 结论
boundaries:
  - 未得到用户授权不得加 --yes
  - 不替代 dev-workitem 的任务回填
  - 不在网页上手动改状态
failure_codes:
  - code: STRICT_MATCH
    meaning: 平台拒绝完成，任务保持未完成并走降级路径
  - code: PROJECT_AMBIGUOUS
    meaning: 无法唯一确定 project_no
gates:
  - 用户明确要求完成并授权后才能执行写入
---

# 任务完成

每次执行或重跑先重新读取本文件。固定执行顺序：**完成任务 → 填写工时 → 创建开发任务**。三个动作分别执行本 Skill 的 Python 脚本，由脚本调用 MCP；不改成网页操作，不直接手动调用 MCP，不先创建开发任务。

执行前只做资料查询和参数准备：核对任务、产品、已回填且主题一致的设计方案、已有工时与关联开发任务。工作日期未指定用用户时区当天，工时未指定用用户授权的 **8 小时**，完成进度 **100%**，工作描述根据实际完成内容填写。开发任务默认取流程上下文与固定规则：处理人 `executor`（缺省 `flow_owner`）、预估工时 8 小时、要求完成时间首次执行日 +10 天的 `23:59:59`、审核不需要；用户显式指定时以用户为准。开发预估工时与设计填报 8 小时是两条独立规则，禁止互相套用或累加。

下面命令以本 Skill 目录为当前目录；从其他目录执行时使用脚本绝对路径，并用 `--project-dir` 指向实际项目。替换所有示意值。用户已授权完成时直接带 `--yes` 执行，`--dry-run` 仅预览，不能算已提交。

凭据只从环境变量 `HUNDSUN_DEVOPS_ACCESS_KEY` 读取；`.mcp.json` 里写明文会被三个脚本拒绝（exit 3）。

## 第一步：调用任务完成接口

执行 `scripts/finish_task.py`，内部调用 MCP `finish_task`：

```bash
python3 scripts/finish_task.py --project-dir "项目根目录" --task-no "实际任务编号" --product-no "实际产品编号" --hours 8 --description "本次实际工作内容" --yes
```

参数映射：`tproduct_id` 为产品编号，`task_nums` 为当前任务编号，`real_workload` 为数字工时。保留已回填的设计方案，不用 `suggestion` 覆盖正文。用户指定工时时替换8。

检查脚本退出码、业务 `code=200`，再通过脚本查询实际任务状态。成功后进入第二步。

平台返回 `strict_match` 时进入**降级路径**：保留平台原文，任务保持未完成，第二、三步照常执行，进度按平台真实值填写（不得写 100），最终报告 `PARTIAL`，并明确「完成动作需在效能平台网页端人工执行」。不换网页代做、不调整严格匹配开关、不伪造进度、不重复调用完成接口。已实测：进行中任务可以填报工时（进度 0 被平台接受，`real_workload` 正常入账），所以完成被拒不影响第二、三步。

严格匹配开关没有 MCP 读取接口：`get_project_check_config` 只返回变更卡点，产品与项目详情也没有该字段。不要在执行前预检该开关，以本接口返回的 `strict_match` 为准。

## 第二步：填写工时

执行 `scripts/submit_workload.py`，内部调用 MCP `submit_task_workload`。传入工作日期、任务编号、工时、100%进度及实际工作描述。

完成接口本身也会登记工时，而工时接口对同日记录累加。先核对第一步及当天已有入账数，再用 `--hours-already-recorded` 传入已核实的同日总额；`--hours` 表示本次期望的当天总工时，脚本只提交差额。默认总额8小时，第一步已确认入账8小时且当天无其他记录时，仍调用第二步但追加0小时，提交进度与描述：

```bash
python3 scripts/submit_workload.py --project-dir "项目根目录" --task-no "实际任务编号" --work-date "yyyy-MM-dd" --hours 8 --hours-already-recorded 8 --progress 100 --description "本次实际工作内容" --yes
```

第一步被 `strict_match` 拒绝时任务仍未完成，`--progress` 必须取 `get_task_info` 回读的 `finish_percentage` 真实值（通常 0），禁止填 100。

若已核实当天未入账，`--hours-already-recorded` 使用0；存在其他同日工时时按真实总额处理，不重复加8。没有明细不能推断入账为0；无法确认时停止并说明第二步待核对。用户指定非当天日期时，第一步接口没有日期参数，执行前须说明其只能登记当天，不能悄悄改日期。

第二步不因第一步已带工时就省略。零增量是否被平台接受，以真实响应和回读为准；拒绝时报告第二步失败，不改为追加8小时。核对日期、总工时、进度及描述后进入第三步。

## 第三步：创建开发任务

执行 `scripts/create_task.py`，内部调用 MCP `create_task`：

```bash
python3 scripts/create_task.py --project-dir "项目根目录" --task-name "开发：实际需求名称" --product-no "实际产品编号" --project-no "实际项目编号" --priority "实际优先级" --task-type 2 --assignee "实际开发账号" --story-num "实际需求编号" --pre-task "第一步完成的设计任务编号" --estimate-hours "开发预估小时" --version-no "实际修改版本" --estimate-finish "yyyy-MM-dd HH:mm:ss" --yes
```

使用开发类型 `2`，`pre_task_number` 关联第一步的设计任务，`story_num` 关联原需求。默认值：处理人取流程上下文 `executor`（缺省用 `flow_owner`）；预估工时 **8 小时**；要求完成时间取首次执行日 **+10 天**的 `23:59:59`；审核 **默认不需要**（`review_mark=0`）。用户显式指定时以用户为准；明确要求审核时才加 `--review --reviewer "实际审核账号"`。

### project_no 解析顺序（禁止因取不到就判阻塞）

任务与需求上的 `project_no` 常为 `null`，此时必须按顺序解析，取到唯一值即继续建单：

1. 同需求任务：`get_task_list(tproduct_id=<product_no>, req_num=<story_num>)`，取任务上的 `project_no`；非空且唯一即用。
2. **Version 反查项目**：`get_task_list(tproduct_id=<product_no>, version_no=<本次 version_no>)`，取返回任务里 distinct 的 `project_no`。恰好 1 个即该 Version 所属项目，直接使用；0 个或多个才停止并报告 `PROJECT_AMBIGUOUS`。
3. 前两步都取不到才向用户索要，禁止猜选。

`get_task_list` 的 `project_no_list` / `projectNoList` / `reqNum` 会被平台静默忽略并返回全量，不能用来验证项目归属。详细口径见 `skills/dev-workitem/references/project-version-discovery.md`。

### 批量建单

一个需求拆多个任务时，用列表（Python list 或 JSON 文件）逐项调用 `create_task.py`，禁止 `for m in $未加引号的变量` 这类 shell 循环——zsh 不做词分割，会把整个列表当成一个参数，建出名称拼接、描述为空的脏单，而平台无删单接口、任务名不可修改。每批先 `--dry-run`，再 `--yes`。

第一步未完成（`strict_match` 降级路径）时仍按此关联创建：已实测平台接受进行中的前置任务（回读 `design_task_numbers` 含该设计任务）。若被拒则报告第三步失败，不摘掉 `pre_task_number` 绕过。

`create_task.py` 在创建前自动按 产品 + 项目 + 类型 + 名称 + 版本 查重；命中时输出 `reused: true` 与已有任务编号，不重复创建。候选超过一页（60 条）时脚本拒绝创建，要求人工核对。平台任务清单不返回来源设计任务字段，关联关系须在创建后回读确认。回读新任务编号、处理人、工时、版本、完成时间、审核配置及关联关系。

## 返回结果与失败恢复

查询及回读同样通过本 Skill 的 `scripts/query_task.py` 调用 MCP `get_task_info` 或 `get_task_list`，输入参数以实际工具定义为准：

```bash
python3 scripts/query_task.py --project-dir "项目根目录" --tool get_task_info --arguments '{"task_number":"实际任务编号"}'
```

分别报告三步的成功、失败或未执行状态及证据；三步均核对成功才说完成。前一步失败时不越过它执行下一步；唯一例外是第一步命中 `strict_match` 的降级路径，此时第二、三步继续执行但进度按真实值。超时先查询是否生效，恢复时从未完成步骤接续，不重做已成功的写入，不重复填工时或建开发任务。任务已完成不等于整个 Skill 已完成，仍须检查第二、三步。

默认不新增报告或日志文件，不重新设计、生成 Word、改写设计方案或删除已有附件。
