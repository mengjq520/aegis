---
name: git-convention
type: rule
description: Git 提交信息规范和分支管理约束
version: 0.1.0
targets: [cursor, claude]
alwaysApply: true
priority: 50
---

# Git 提交规范

## 提交信息格式

```
<type>(<scope>): <subject>

[body - 可选，说明 why，不是 what]

[footer - 可选，关联任务单]
```

**type 取值**

| type       | 含义                         |
| ---------- | ---------------------------- |
| `feat`     | 新功能                       |
| `fix`      | Bug 修复                     |
| `refactor` | 重构（不影响功能）           |
| `perf`     | 性能优化                     |
| `test`     | 新增或修改测试               |
| `docs`     | 文档变更                     |
| `chore`    | 构建/工具/依赖变更           |
| `hotfix`   | 生产紧急修复（必须含此前缀） |

**scope** 为受影响的模块，如 `user-api`、`auth-service`、`db-migration`。

**subject** 中文动词开头，50 字以内，不加句号。

## 绝对禁止

- 禁止直接 `git commit -m "..."` 裸命令提交，必须通过 `git-commit-workflow` skill
- 禁止 `git push --force` / `git push -f`（已被 deny 权限和 bash-guard 双重拦截）
- 禁止 `WIP`、`tmp`、`test` 等无意义提交进入主分支
- 禁止一次 commit 混入多个不相关改动

## 分支命名

```
feat/<task-id>-<short-desc>     # 功能开发
fix/<task-id>-<short-desc>      # Bug 修复
hotfix/<task-id>-<short-desc>   # 生产紧急修复
refactor/<scope>-<short-desc>   # 重构
```

## 人工闸门

- 提交前必须先执行 `update-task-info` skill 回填任务单
- commit 信息由 `git-commit-workflow` skill 引导生成，不允许跳过
