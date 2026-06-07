# 开发模式库（Patterns）

## 是什么

这里存放**项目特定的开发操作规范**，由开发团队在实际任务中积累。

每个 pattern 文件回答三个问题：
1. **改哪些文件**（按顺序，有路径约束）
2. **禁止改什么**（已知边界，hook 硬约束）
3. **踩过哪些坑**（通过 confirm 步骤提醒）

## 和 workflows/ 的区别

| 项目 | workflows/*.yml | patterns/*.yml |
| --- | --- | --- |
| 作用 | 端到端任务编排 | 项目特定操作规范 |
| 触发方式 | slash command | do-task 执行前自动匹配 |
| 内容粒度 | 步骤流程 | 文件级路径约束 + 分步执行 |
| 谁来写 | 框架维护者 | 任何开发人员 |

## 路径约束机制

Pattern 步骤可声明 `paths.allow_keywords` 和 `paths.deny_keywords`：
- `hooks/pre-plan-write-guard.sh` 读取运行记录中的当前步骤约束
- 写文件时自动校验路径，不符合则 **deny**（硬阻断，非提示）

## 如何使用

`/do-task` 执行时自动扫描此目录，按任务类型匹配 pattern：
1. 匹配到 → 展示步骤，用户确认后分步执行（有路径约束）
2. 未匹配 → 走通用流程，完成后提示是否沉淀为新 pattern

## 如何贡献新 Pattern

1. 参考 `_template.md` 的格式说明
2. 创建 `<动词>-<对象>.yml`（如 `add-api-endpoint.yml`）
3. 定义 steps：先 confirm 确认前置信息，再 code 步骤按层次改代码
4. 关键：`deny_keywords` 要覆盖当前步骤不该碰的所有层
5. 在本文件下方表格中登记

## 现有 Patterns

| Pattern 文件 | 触发关键词 | 适用场景 |
| --- | --- | --- |
| `add-db-field.yml` | 添加字段、新增字段、add column | 为已有数据库表新增字段 |
| `add-api-endpoint.yml` | 新增接口、新增API、add api、add endpoint | 新增后端 API 接口 |
