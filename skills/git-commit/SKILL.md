---
name: git-commit
description: 仅在明确授权且宿主允许时按公司模板提交精确变更。
disable-model-invocation: true
---

# git-commit

检查分支、范围及已暂存内容。项目要求更新时使用 script/git-update.sh，冲突即停。用 script/git-status.sh 核对，逐文件暂存。复制 template/commit-template.txt 到系统临时文件并填写。运行 `sh "$SKILL_DIR/script/git-commit.sh" -f "$COMMIT_MSG"`，核实提交号和文件清单。不推送，不绕过权限。

调用前按需读取 [参数与结果契约](references/contract.md)。脚本路径相对本技能目录。
