---
name: git-commit
description: 按公司规范完成 Git 提交：编写提交信息、精确暂存、模板提交。触发：提交代码、git commit、编写提交信息、按规范提交、git-commit。
disable-model-invocation: true
---

# Git 提交工作流

只提交，不推送，不建 PR。

## 规则

- 必须用公司模板 `template/commit-template.txt` 提交，禁止 `git commit -m`。Git Hook 会拒绝不匹配模板的提交，修正后仍经本 Skill 脚本提交，不绕过 Hook。
- 先定位本 Skill 的目录记为 `SKILL_DIR`，不要假设当前目录下有 `script/` 或 `template/`。脚本只执行，不读取源码，除非用户明确要求修改或查看脚本。
- 用 `git add <file>` 精确暂存，不用 `git add .`；`.DS_Store`、`.idea/`、`__pycache__/`、`*.pyc` 等非项目文件不提交。
- `git pull` 出现合并冲突时，提示用户手动解决后再继续。

## 授权与版本

- 授权来源：用户在当前请求中直接要求提交，或 `authorization_source` 指向用户明确批准的上层工作流提交步骤。仅凭任务已完成、流程走到末尾或自行判断，不构成授权。授权满足后不再询问。
- 版本：`deploy.xml` 或发布包版本未定稿，本身不阻塞提交。项目规范说明版本由分支或构建推导时，核实分支与规则后继续，不把构建输出中的版本当作须手改的源文件值。只有待提交的受控源文件确实要求人工决定版本，且规范与分支都给不出权威值时才阻塞，并写明具体文件与所缺决策。

## 步骤

1. `sh "$SKILL_DIR/script/git-update.sh"` 更新代码。
2. `sh "$SKILL_DIR/script/git-status.sh"` 看变更，`git branch --show-current` 确认分支，逐文件 `git diff` 检查。
3. 调用 `dev-hub/get_task_info` 取字段值（见下）。
4. 精确暂存。
5. 复制模板并填写后提交：

   ```bash
   COMMIT_MSG="$(mktemp "${TMPDIR:-/tmp}/aegis-commit-XXXXXX")"
   cp "$SKILL_DIR/template/commit-template.txt" "$COMMIT_MSG"
   # 只填各字段冒号后的值，保留标签名
   sh "$SKILL_DIR/script/git-commit.sh" -f "$COMMIT_MSG"
   ```

   提交前自检：五个字段各出现一次且顺序正确，`[修改单编号]`、`[任务编号]`、`[修改补充说明]` 有值。模板放在系统临时目录，不在仓库里建文件。
6. `git log --oneline -10` 确认提交信息清晰。

## 模板字段

必须生成完整字段行，如 `[任务编号]:T202603204282-5`，不能替换标签名本身。

| 字段 | 取值 |
| --- | --- |
| `[修改单编号]` | 优先取 MCP 返回值；没有且有任务编号时填任务编号 |
| `[缺陷编号]` | MCP 返回值或本次用户输入里的缺陷编号（如有）。出现缺陷编号必须填在此字段，不能只写在补充说明里；补充说明含 GVE／CVE 编号时 Hook 要求它同时出现在此字段 |
| `[任务编号]` | MCP 返回值（如有） |
| `[需求编号]` | MCP 返回值（如有） |
| `[修改补充说明]` | 根据代码更改生成 |
