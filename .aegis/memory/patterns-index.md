# Pattern 索引

> 由 `aegis-memory.js`（op=distill）自动维护。
> 手动更新时同步修改 `workflows/patterns/README.md`。

## 当前 Patterns

| 文件 | 任务类型 | 触发关键词 | 步骤数 |
| --- | --- | --- | --- |
| `add-db-field.yml` | 数据库字段变更 | 添加字段、新增字段、add column | 6 |
| `add-api-endpoint.yml` | 新增 API 接口 | 新增接口、新增API、add api、add endpoint | 7 |

## 使用说明

`aegis-memory.js` 在任务开始时会：
1. 读取此索引快速匹配 pattern（无需遍历所有 .yml）
2. 结合任务描述和历史记录综合推荐
3. 匹配度 > 0.8 时自动提示用户确认使用该 pattern

## 任务类型分类

| 类型 | 说明 | 对应 Pattern |
| --- | --- | --- |
| `add-db-field` | 为已有表新增字段 | add-db-field.yml |
| `add-api` | 新增接口或服务方法 | 待补充 |
| `fix-bug` | 问题修复 | 无（走通用流程）|
| `refactor` | 代码重构 | 无（走通用流程）|
| `config-change` | 配置变更 | 无（走通用流程）|
| `security-fix` | 安全问题修复 | 无（走通用流程）|
