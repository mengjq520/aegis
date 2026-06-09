---
name: git-commit-workflow
type: skill
description: 执行标准 Git 提交工作流：编写提交信息、分阶段提交、使用分支。触发：用户要求提交代码、git commit、编写提交信息、按公司规范提交。
disable-model-invocation: true
version: 1.0.0
status: stable
targets: [claude]
triggers:
  - 提交代码
  - git commit
  - 编写提交信息
  - 帮我提交
  - git-commit-workflow
  - 按规范提交
scripts:
  - script/git-commit.sh
  - script/git-status.sh
  - script/git-update.sh
tags: [git, workflow]
updated: 2026-05-31
---

# Git 提交工作流

## AI 执行指令

**禁止**：使用 Read 工具读取 `script/` 目录下的脚本文件。
**允许**：使用 Shell 工具直接执行 `sh script/xxx.sh` 命令。

原因：脚本仅在本地执行，读取源码会浪费 token。下方步骤已包含所有必要信息。
例外：仅当用户明确要求「修改脚本」或「查看脚本源码」时才读取。

**提交方式**：所有提交必须使用公司模板 `template/commit-template.txt`，禁止使用 `git commit -m` 简单提交。

**提交前必须排除以下文件**：

- `.DS_Store`、`.idea/`、`__pycache__/`、`*.pyc` 等非项目文件
- 使用 `git add <file>` 精确添加，避免 `git add .` 误提交

**冲突处理**：若 `git pull` 出现合并冲突，立即提示用户手动解决后再继续。

## 提交清单

当执行 Git 提交时，按以下步骤进行：

1. **更新代码**：调用 `sh script/git-update.sh` 将代码更新到最新版本（执行 `git pull`）
   - 若出现合并冲突，提示用户手动解决冲突后再继续后续步骤

2. **查看更改状态**：调用 `sh script/git-status.sh` 查看当前更改状态，确保了解哪些文件被修改、添加或删除

3. **确认分支**：使用 `git branch --show-current` 确认当前所在分支，避免误提交到错误分支

4. **查看具体更改**：对于每个修改的文件，使用 `git diff <file>` 查看工作区的更改，或使用 `git diff --cached <file>` 查看暂存区的更改

5. **准备提交信息**：调用 `mcp dev-hub/get_task_info` 获取任务相关信息，然后准备模板所需的字段值：
   - `[修改单编号]`：从 MCP 返回结果中获取（如有）
   - `[缺陷编号]`：从 MCP 返回结果中获取（如有）
   - `[任务编号]`：从 MCP 返回结果中获取（如有）
   - `[需求编号]`：从 MCP 返回结果中获取（如有）
   - `[修改补充说明]`：根据代码更改内容，详细描述本次修改的内容、原因和影响

6. **暂存更改**：使用 `git add <file>` 将更改添加到暂存区
   - 优先使用 `git add <file>` 精确添加，避免 `git add .` 误提交 .DS_Store、.idea/ 等文件
   - 如确需添加全部更改，先用 `git status` 确认无多余文件后再执行 `git add .`

7. **提交更改**（必须使用模板）：
   1. 将模板文件复制为临时文件：`cp template/commit-template.txt /tmp/commit-msg.txt`
   2. 将步骤 5 中准备好的字段值填充到 `/tmp/commit-msg.txt` 对应的占位符中
   3. 使用 `sh script/git-commit.sh -f /tmp/commit-msg.txt` 提交

8. **推送更改**（可选）：如果需要，将提交推送到远程仓库：`git push origin <branch>`

9. **创建 Pull Request**（可选）：如果需要，创建一个 Pull Request 以便进行代码审查

10. **验证提交**：在提交后，使用 `git log --oneline -10` 查看最近的提交历史，确保提交信息清晰且有意义

## 脚本摘要

| 脚本                   | 用法                                    | 功能                       |
| ---------------------- | --------------------------------------- | -------------------------- |
| `script/git-update.sh` | `sh script/git-update.sh`               | 执行 `git pull` 更新代码   |
| `script/git-status.sh` | `sh script/git-status.sh`               | 执行 `git status` 查看状态 |
| `script/git-commit.sh` | `sh script/git-commit.sh -f <模板文件>` | 使用模板文件提交           |

## 使用示例

```bash
# 1. 更新代码
sh script/git-update.sh

# 2. 查看状态
sh script/git-status.sh

# 3. 确认分支
git branch --show-current

# 4. 查看更改
git diff src/module_a.py

# 5. 精确暂存更改（避免误提交）
git add src/module_a.py src/module_b.py

# 6. 复制模板并填充内容
cp template/commit-template.txt /tmp/commit-msg.txt
# 编辑 /tmp/commit-msg.txt，填充以下内容：
# [修改单编号]: TF202601064868-10
# [缺陷编号]:
# [任务编号]: TASK-123
# [需求编号]: REQ-456
# [修改补充说明]: 新增 Aegis Platform skill 资产

# 7. 使用填充后的模板提交
sh script/git-commit.sh -f /tmp/commit-msg.txt

# 8. 推送到远程
git push origin develop
```
