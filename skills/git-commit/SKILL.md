---
name: git-commit
type: skill
description: 按公司规范完成 Git 提交：编写提交信息、精确暂存、模板提交。触发：提交代码、git commit、编写提交信息、按规范提交、git-commit。
disable-model-invocation: true
version: 1.2.1
status: stable
responsibility: 完成一次符合公司规范的代码提交闭环
targets: [claude]
tier: core
risk: high
triggers:
  - 提交代码
  - git commit
  - 编写提交信息
  - 帮我提交
  - git-commit
  - 按规范提交
dependencies:
  mcp:
    - dev-hub
  scripts:
    - script/git-commit.sh
    - script/git-status.sh
    - script/git-update.sh
inputs:
  - name: message_hint
    required: false
    description: 用户提供的提交说明线索；可从对话与 diff 推导
  - name: task_nums
    required: false
    description: 任务/修改单等编号；优先从 dev-hub 查询填充模板
outputs:
  - name: commit_result
    format: both
    description: 人类可读提交摘要；JSON 含 branch、commit、files、status
boundaries:
  - 仅在用户明确要求提交时执行
  - 禁止 git commit -m 简单提交；必须使用公司模板
  - 禁止 --no-verify / --no-gpg-sign 等跳过 hook
  - 禁止 git add . 盲目暂存；须精确 add 并排除无关文件
  - 不自动 push；push/PR 仅在用户明确要求时执行
failure_codes:
  - code: USER_GATE_REQUIRED
    meaning: 用户未明确要求提交，拒绝执行
  - code: MERGE_CONFLICT
    meaning: git pull 冲突，须用户手动解决后再继续
  - code: EMPTY_DIFF
    meaning: 无可提交变更
  - code: TEMPLATE_MISSING
    meaning: commit 模板或提交脚本缺失
gates:
  - commit-confirm
tags: [git, workflow]
updated: 2026-11-17
---

# Git 提交工作流

## AI 执行指令

**禁止**：使用 Read 工具读取 `script/` 目录下的脚本文件。
**允许**：使用 Shell 工具直接执行 `sh script/xxx.sh` 命令。

原因：脚本仅在本地执行，读取源码会浪费 token。下方步骤已包含所有必要信息。
例外：仅当用户明确要求「修改脚本」或「查看脚本源码」时才读取。

**提交方式**：所有提交必须使用公司模板 `template/commit-template.txt`，禁止使用 `git commit -m` 简单提交。
执行脚本与读取模板时，不要假设当前工作目录就是 skill 目录；必须先定位当前 skill 的 base directory，再基于该目录拼接 `script/` 与 `template/` 下的文件绝对路径后执行。

**提交前必须排除以下文件**：

- `.DS_Store`、`.idea/`、`__pycache__/`、`*.pyc` 等非项目文件
- 使用 `git add <file>` 精确添加，避免 `git add .` 误提交

**冲突处理**：若 `git pull` 出现合并冲突，立即提示用户手动解决后再继续。

## 提交清单

当执行 Git 提交时，按以下步骤进行：

1. **更新代码**：调用 `sh script/git-update.sh` 将代码更新到最新版本（执行 `git pull`）
   - 若出现合并冲突，提示用户手动解决冲突后再继续后续步骤
   - `git pull` 会带入他人新代码，可能使本地改动与依赖不匹配。本次提交涉及代码改动时，pull 后必须重新编译（如 `mvn -pl <module> -am compile -DskipTests`）确认通过，再进入暂存与提交；编译失败按普通构建错误处理，不得带病提交

2. **查看更改状态**：调用 `sh script/git-status.sh` 查看当前更改状态，确保了解哪些文件被修改、添加或删除

3. **确认分支**：使用 `git branch --show-current` 确认当前所在分支，避免误提交到错误分支

4. **查看具体更改**：对于每个修改的文件，使用 `git diff <file>` 查看工作区的更改，或使用 `git diff --cached <file>` 查看暂存区的更改

5. **准备提交信息**：调用 `mcp dev-hub/get_task_info` 获取任务相关信息，然后准备模板所需的字段值：
   - `[修改单编号]`：优先从 MCP 返回结果中获取其值并填写到 `[修改单编号]:` 后面；若未获取到修改单编号且已获取到任务编号，则将任务编号填写到 `[修改单编号]:` 后面
   - `[缺陷编号]`：从 MCP 返回结果中获取其值（如有），只填写到 `[缺陷编号]:` 后面
   - `[任务编号]`：从 MCP 返回结果中获取其值（如有），只填写到 `[任务编号]:` 后面
   - `[需求编号]`：从 MCP 返回结果中获取其值（如有），只填写到 `[需求编号]:` 后面
   - `[修改补充说明]`：根据代码更改内容生成其值，只填写到 `[修改补充说明]:` 后面
   - 严禁替换 `[修改单编号]`、`[缺陷编号]`、`[任务编号]`、`[需求编号]`、`[修改补充说明]` 这些标签名本身
   - 必须按完整字段行生成最终结果，例如 `[任务编号]:T202603204282-5`，不能生成 `T202603204282-5:` 这类标签名被覆盖的格式
   - **需求挂多个版本时，`[修改单编号]`/`[任务编号]` 必须取当前分支版本对应的任务号**：先按 `rules/common/git-convention.md`「版本分支识别」确认当前分支所属版本（`develop` 看根 `pom.xml` 版本），只写该版本任务号，禁止把其他版本的任务号写进本版本提交

6. **暂存更改**：使用 `git add <file>` 将更改添加到暂存区
   - 优先使用 `git add <file>` 精确添加，避免 `git add .` 误提交 .DS_Store、.idea/ 等文件
   - 如确需添加全部更改，先用 `git status` 确认无多余文件后再执行 `git add .`

7. **提交更改**（必须使用模板）：
   1. 先定位当前 skill 的 base directory，记为 `SKILL_DIR`；不要假设当前工作目录下存在 `script/` 或 `template/`
   2. 在系统临时目录复制模板，不要在仓库里建 `.aegis/tmp`：`COMMIT_MSG="$(mktemp "${TMPDIR:-/tmp}/aegis-commit-XXXXXX")" && cp "$SKILL_DIR/template/commit-template.txt" "$COMMIT_MSG"`
   3. 将步骤 5 中准备好的字段值写入 `$COMMIT_MSG` 对应字段行的冒号后面；只能重建完整字段行，或仅替换冒号后的值，不能替换标签名本身
   4. 提交前先自检 `$COMMIT_MSG` 是否仍包含以下前缀：`[修改单编号]:`、`[缺陷编号]:`、`[任务编号]:`、`[需求编号]:`、`[修改补充说明]:`
   5. 使用绝对路径执行提交脚本：`sh "$SKILL_DIR/script/git-commit.sh" -f "$COMMIT_MSG"`

8. **推送更改**（可选）：如果需要，将提交推送到远程仓库：`git push origin <branch>`

9. **创建 Pull Request**（可选）：如果需要，创建一个 Pull Request 以便进行代码审查

10. **验证提交**：在提交后，使用 `git log --oneline -10` 查看最近的提交历史，确保提交信息清晰且有意义

## 脚本摘要

| 脚本                   | 用法                                                 | 功能                       |
| ---------------------- | ---------------------------------------------------- | -------------------------- |
| `script/git-update.sh` | `sh "$SKILL_DIR/script/git-update.sh"`               | 执行 `git pull` 更新代码   |
| `script/git-status.sh` | `sh "$SKILL_DIR/script/git-status.sh"`               | 执行 `git status` 查看状态 |
| `script/git-commit.sh` | `sh "$SKILL_DIR/script/git-commit.sh" -f <模板文件>` | 使用模板文件提交           |

## 使用示例

```bash
# 0. 先定位当前 skill 目录
SKILL_DIR="/path/to/repo/.claude/skills/git-commit"

# 1. 更新代码
sh "$SKILL_DIR/script/git-update.sh"

# 2. 查看状态
sh "$SKILL_DIR/script/git-status.sh"

# 3. 确认分支
git branch --show-current

# 4. 查看更改
git diff src/module_a.py

# 5. 精确暂存更改（避免误提交）
git add src/module_a.py src/module_b.py

# 6. 复制模板并填充内容（系统临时文件，不进仓库）
COMMIT_MSG="$(mktemp "${TMPDIR:-/tmp}/aegis-commit-XXXXXX")"
cp "$SKILL_DIR/template/commit-template.txt" "$COMMIT_MSG"
# 编辑 $COMMIT_MSG，只填写每个字段冒号后面的值，保留标签名不变：
# [修改单编号]:TF202601064868-10
# [缺陷编号]:
# [任务编号]:TASK-123
# [需求编号]:REQ-456
# [修改补充说明]:新增信息披露XBRL项目的skill技能

# 7. 使用填充后的模板提交
sh "$SKILL_DIR/script/git-commit.sh" -f "$COMMIT_MSG"

# 8. 推送到远程
git push origin develop
```
