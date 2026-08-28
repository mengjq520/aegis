# Pattern 索引

> 由 `add-pattern.yml` 维护；新增 pattern 后同步更新本文件。

## 当前 Patterns

| 文件                       | 任务类型           | 触发关键词                       | 步骤数 |
| -------------------------- | ------------------ | -------------------------------- | ------ |
| `add-db-field.yml`         | 数据库字段变更     | 添加字段、新增字段、add column   | 7      |
| `add-api-endpoint.yml`     | 新增 API 接口      | 新增接口、add api、add endpoint  | 7      |
| `fix-bug.yml`              | 缺陷修复           | 修 bug、修缺陷、fix bug、hotfix  | 5      |
| `config-change.yml`        | 配置变更（非生产） | 配置变更、config change、加开关  | 3      |
| `add-permission-check.yml` | 鉴权/权限校验改动  | 加权限、鉴权、权限校验、越权修复 | 4      |

## 使用说明

`/do-task` 在「分类与记忆检索」阶段必须：

1. 根据任务描述/标题匹配 triggers
2. 向用户展示候选 pattern（或明确「无匹配」）
3. 用户选择「采用 / 不采用」后写入运行记录「当前模式步骤」与「度量.采用 Pattern」

未完成上述确认前，不得进入「执行开发」。

## 任务类型分类

| 类型            | 说明               | 对应 Pattern                                                                  |
| --------------- | ------------------ | ----------------------------------------------------------------------------- |
| `add-db-field`  | 为已有表新增字段   | add-db-field.yml                                                              |
| `add-api`       | 新增接口或服务方法 | add-api-endpoint.yml                                                          |
| `fix-bug`       | 问题修复           | fix-bug.yml                                                                   |
| `refactor`      | 代码重构           | 无（通用流程）                                                                |
| `config-change` | 配置变更           | config-change.yml                                                             |
| `security-fix`  | 安全问题修复       | 涉及权限校验时用 add-permission-check.yml；其余先 fix-bug + security-reviewer |
