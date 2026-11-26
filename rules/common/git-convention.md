---
name: git-convention
type: rule
description: Git 提交、分支、commit message、禁止 git commit -m 裸提交
version: 0.2.0
alwaysApply: false
---

# Git 提交规范

下列条款均为必须。未写出的习惯不作为闸门。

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

- 禁止直接 `git commit -m "..."` 裸命令提交，必须通过 `git-commit` skill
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

## 版本分支识别

- 【强制】`develop` 是持续版本分支，其所属版本以根 `pom.xml` 的 `<version>` 去掉 `-SNAPSHOT` 为准（如 `202601.10.000-SNAPSHOT` 即 `ISMS6.5V202601.10.000`），禁止凭分支名或印象判断。
- 【强制】其他版本以远程 `origin/<版本号>-develop` 分支为准；识别时用 `git show origin/<分支>:pom.xml` 核对 pom 版本，分支名与 pom 不一致时以 pom 为准。
- 【强制】查不到对应 `-develop` 分支即视为该版本分支尚未拉出：停止并告知用户，禁止自行 `git branch` / `git worktree add` 创建版本分支，禁止猜测分支名重试。
- 【强制】提交信息的「修改单编号」「任务编号」必须使用**当前分支版本**对应的任务单号；需求挂多个版本时，不得把其他版本的任务号写进本版本提交。
- 【强制】同一需求的代码落到多个版本时，本版本提交只引用本版本任务号，其他版本在各自分支独立提交后再推送。

## 人工闸门

- 提交前必须先执行 `dev-workitem` 的 `backfill` 模式回填任务单
- commit 信息由 `git-commit` skill 引导生成，不允许跳过
