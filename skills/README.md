# Skills（源目录）

## 安装范围

| 集合 | 命令 | 说明 |
| --- | --- | --- |
| core | `bin/aegis sync` / `bin/aegis install` | `install-manifest.json` → `core` |
| optional | `bin/aegis install --optional` | 按需，不进入本仓 `.claude/skills` |

## core 列表（12）

dev-morning-task-fetch、devhub-task-decomposer、git-commit-workflow、**xml-encoding-safe-edit**、**update-task-info**、skill-creator、skill-vetter、content-research-writer、docx、pdf、pptx、xlsx

> **must-call**：`update-task-info`（任务单）、`xml-encoding-safe-edit`（.xml）、`git-commit-workflow`（commit）——见 `CLAUDE.md`。

## optional 说明

- `dataset-method-analyzer`：历史 XBRL 分析，默认不装
- `playwright-cli`、`opencli` 等：按个人需要 `--optional` 安装

## 已删除

`document-skills/` 已移除（与顶层 docx/pdf/pptx/xlsx 重复）。

新增 skill：走 `/add-skill` 或 `workflows/add-skill.yml`，并更新 `install-manifest.json`。
