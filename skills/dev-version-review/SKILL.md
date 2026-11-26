---
disable-model-invocation: true
name: dev-version-review
description: 在DEV-00独立核验真实修改Version、版本映射、逐仓库实际分支及HEAD和授权路径；用于版本准备后的准入检查，不执行切换。
---

# 版本工作区独立检查

先读取[共同契约](../../workflows/policies/dev-node-contract.md)。只处理DEV-00，工作区可以包含多个独立仓库，不把Version直接当Git分支。

## 执行步骤

1. 独立读取实际任务、项目版本映射、dev-workspace.json和原工作区真实Git仓库；不要只相信执行报告或继承其会话。若所需事实无法访问，BLOCKED。
2. 核对task_no、product_no、modify_version、映射批准来源和内容摘要，确认映射enabled=true且精确唯一匹配。独立从任务范围验证必需仓库集合，无漏仓库、无无关切换。工作区并非Git仓库时仍逐仓库验证。
3. 解析真实路径，确认effective_workspace等于原授权工作区；每个repo_path在授权范围且远程身份正确。存在新worktree路径但无客户端实际重绑回读证据时BLOCKED；首期不放行该情形。
4. 逐仓库实际读取分支、HEAD、status、worktree占用及进行中操作；独立解析精确引用与基线commit，按明确exact/contains_baseline/release_tip策略验证。核对任务分支归属，禁止仅凭名称相似或HEAD格式判PASS。
5. 对比准备前后记录，确认原未提交修改受保护、无未经授权丢弃/强制切换/重置或无关仓库操作。任何仓库FAILED/NOT_RUN或证据缺失都不允许整体PASS。缺失证据用BLOCKED，已证实错版本或越权用FAIL。
6. 写dev-workspace-review.md，含执行run_id、清单SHA-256、映射摘要、逐仓库实际分支/HEAD、核验命令/退出码/脱敏日志、结果和问题。PASS必须绑定本次清单与全部实际仓库事实；不修改执行清单为自洽，更不能自行切换分支修复。
7. 输出PASS/FAIL/BLOCKED和建议下一节点，实际引擎放行由平台检查返回协议决定。不得伪造平台业务码或宣称自动回流。后续DEV-01读本报告重新核对基线；后续开发阶段按授权代码/HEAD演进核查。


## 资源及交付

读取[版本映射示例](assets/version-map.example.json)理解字段；示例未启用且不包含真实映射，不直接用于切换。
使用[工作区清单结构](assets/dev-workspace.template.json)生成或核对原工作区 `dev/<task_no>/DEV-00/dev-workspace.json`；配套 `dev-workspace.md` 和独立 `dev-workspace-review.md`。
JSON仅是跨节点文件契约，不是平台自动变量或引擎代码。
