# 完成接口

按 get_task_info 核对任务及 tproduct_id。开发字段来源如下。

   - `modified_file`：实际修改的文件清单。
   - `edit_description`：实际修改说明。
   - `suggestion`：测试建议。

   - `integrate_attention`：集成注意事项，无则明确写无。
   - `self_test_desc`：真实执行的自测及结果。

update_task_info 仅针对同一任务，append_update=false，包含五项交付字段及产品配置必填项。未知字段报 PRODUCT_FIELDS_UNKNOWN。finish_develop_task 仅适用于审核不通过、开发中或测试不通过，沿用已回读的字段，附 task_nums、tproduct_id、real_workload、description 与实际提效方式。

104 需有效需求定稿，设计需字段和附件均已核实。finish_task 只传 task_nums、tproduct_id、real_workload、description，禁止传 suggestion。已完成跳过关闭。以上完成接口一并记工时，回读前不得补报。既有记录不明先核实，差额为零且接口要求正数时不得虚增。跨日按真实日期拆分，submit_task_workload 只登记已核实的缺额。

## MCP 操作

| 目的 | 工具 | 核验重点 |
| --- | --- | --- |
| 任务识别与结果回读 | `get_task_info` | 任务类型、编号、产品、状态、交付字段 |
| 回填开发资料 | `update_task_info` | 五个指定字段与产品配置要求字段 |
| 查询既有工时 | `get_personal_workload_list` 或任务详情工时记录 | 按任务和工时日期过滤，识别已登记部分以避免重复 |

## 工时描述

`description` 只写完成事项、分项工时与合计，例如“需求澄清 1h，AC 整理 0.5h，合计 1.5h”。估算方法与历史工时核对留在内部回执，不写入平台描述。
