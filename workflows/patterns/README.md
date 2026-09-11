# Patterns

可执行分步开发模式。格式见 `_template.md`。

## 高频（必选库）

| 文件                       | 场景                               |
| -------------------------- | ---------------------------------- |
| `add-db-field.yml`         | 表加字段                           |
| `add-api-endpoint.yml`     | 新后端接口                         |
| `fix-bug.yml`              | 缺陷最小修复（先可红反馈环再改码） |
| `config-change.yml`        | 非生产配置变更                     |
| `add-permission-check.yml` | 新增或修复权限/鉴权校验（HIGH）    |

本文件就是开发 Pattern 索引。禁止再写 `.aegis/memory/`。

`/do-task` 分类阶段必须完成 Pattern 选用确认（采用 / 不采用）后才能开发。
