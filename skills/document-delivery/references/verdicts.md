# 收尾判定规则

由 `document-delivery` 使用。步骤在 SKILL.md，本文件只定义何时返回什么。

## 状态码

| 码 | 条件 |
| --- | --- |
| `TASK_NOT_CONFIRMED` | 任务类型、编号或产品编号无法确认或不一致 |
| `PRODUCT_FIELDS_UNKNOWN` | 产品配置要求的完成字段无法从权威配置与交付证据取得 |
| `WRITE_RESULT_UNKNOWN` | 回填结果未知，回读仍不确定 |
| `TASK_COMPLETION_FAILED` | `finish_develop_task` 因状态不符被拒 |
| `COMMIT_NOT_CONFIRMED` | `git-commit` 未确认，整体为 `PARTIAL` |
| `DESIGN_WRITEBACK_NOT_READY` | `design_writeback_result` 缺失或不是 `READY` |
| `WORKLOAD_UNCERTAIN` | 见 `workload.md` |

## 整体结果

- `READY`：所选分支的平台状态均已回读；开发另有满足适用验收条件的真实验证证据、与验证对象一致的 Git 提交回执与提交号。
- `PARTIAL`：有明确成功部分，提交或其他可分离步骤未确认。
- `BLOCKED`：身份、前置条件、必填资料或平台状态无法确认。

调用回执、命令已执行、本地文件存在，单独都不算交付完成。

## 关闭被拒绝

`finish_task` 不支持启用设计开发严格匹配的产品，属平台能力阻塞。遇到拒绝时保留任务未关闭与失败回执，不改用开发／测试完成接口，不关闭严格匹配配置，不把未验证的“只能界面处理”当作替代能力。

- 严格匹配拒绝：记 `STRICT_MATCH_UNSUPPORTED`。
- 设计任务因前置任务未完成被拒：设计字段与 `technical-design.md` 附件已回读时，按 `workload.md` 单独登记工时并回查，记 `PREDECESSOR_NOT_COMPLETED`。

两者在工时已核验后返回 `CONTINUE_WITH_WARNINGS`，并传递 `completion_error` 与已验证的交付证据，由 design playbook 继续建单。其他拒绝、未知结果、回填缺失或工时不确定不走此分支，也不建单。

## 开发提交

平台关闭失败不代表交付资料无效，身份、交付资料、验收验证和实际变更范围均已核实且提交获授权时可继续提交，平台与 Git 状态分别报告。版本只在提交含需人工决定版本的受控源文件、且规则无法推导时才阻塞，派生的 `deploy.xml` 版本不阻止提交。
