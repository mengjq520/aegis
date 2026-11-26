---
disable-model-invocation: true
name: dev-version-prepare
description: 在DEV-00依据任务修改Version与明确项目映射，逐仓库检查并安全准备原工作区分支；用于开发前版本准入，遇到歧义或脏工作区阻断。
---

# 版本匹配与工作区准备

先读取[共同契约](../../workflows/policies/dev-node-contract.md)。只处理DEV-00，工作区可以包含多个独立仓库，不把Version直接当Git分支。

## 执行步骤

1. 核对本次执行文件的节点身份与真实任务；从平台实际可用只读工具读取任务修改Version。工具名与字段须从运行时文档确认，未替换变量不能作为事实。禁止凭任务标题推断版本。
2. 读取项目已批准的版本映射文件（路径由当前节点输入、项目规范或任务明确提供）。使用 assets/version-map.example.json 仅理解格式，enabled=false 的模板不能用于切换。没有映射时输出NEEDS_CONFIRMATION及缺项，不默认develop或构造release/<Version>。
3. 校验映射唯一匹配product_no、modify_version和授权工作区；由任务范围确定required_repositories，每个必需仓库必须恰有一项，不能靠“发现哪些仓库”代替确认完整范围。对每项解析repo_path真实路径，确认在原授权工作区内、远程身份与配置一致且不存在路径逃逸。仓库相互独立，不要求分支同名。
4. 在所有必需仓库完成只读预检：git根目录、当前分支/HEAD、暂存/未暂存/未跟踪变更、worktree占用，以及merge/rebase/cherry-pick等进行中操作。记录任务关联改动归属，脱敏远程身份。排除无关仓库与生成目录。
5. 解析精确引用：reference.type限定local_branch、remote_branch或tag，分别使用完整refs/heads、refs/remotes或refs/tags查询，拒绝歧义引用和以“-”开头的引用；命令使用参数数组或正确shell转义，不能拼接未经验证的Version执行Shell。Tag须剥离到commit。核实配置要求的expected_commit（如提供）与引用一致。
6. 分支基线策略：exact要求精确提交一致；contains_baseline要求基线是已有任务分支祖先并且该分支有可验证任务归属；release_tip要求任务分支包含本次解析到的发布分支tip。策略须来自项目已确认规则，不自行替换。已存在任务分支只验证、不重置。无法核实任务归属、祖先关系或版本正确性则停止。
7. 所有仓库预检通过后执行原路径准备。已匹配且无未知归属改动时复用并记录，不切换。首次需要切换时所有目标仓库须干净且无进行中操作、目标分支不被其他worktree占用。未跟踪的本节点产物只能在已验证为独立授权输出目录、非代码且不会被目标引用覆盖时单列说明，不能把任意dev目录全部忽略。
8. 仅按明确映射执行普通git switch到已有目标分支，或按明确获准的任务分支名从解析的基线创建新分支。默认仅本地操作；远程引用缺失/新鲜度不足时停止并报告，只有项目明确允许fetch时才获取精确远程引用并重新预检，不自动pull/merge/rebase。Tag仅作新任务分支基线，不在detached HEAD编码。
9. 禁止强制切换、stash、reset、clean、覆盖本地修改、改远程地址、推送、合并及移动已有分支。脏工作区或需要worktree时BLOCKED，列出保护修改和实际客户端重绑所需条件；首期不自动创建worktree。授权范围外目录不得写入。
10. 多仓库中任一步失败，停止后续准备并记录每仓库SUCCESS/FAILED/NOT_RUN及当前位置。已经切换的仓库不自动回滚。重试先回读全部事实，复用已完成步骤；不能将部分成功报告为整体成功。
11. 写dev-workspace.md、dev-workspace.json，逐仓库记录映射来源及内容摘要、required_ref、解析后的baseline_commit、目标task_branch、实际分支/HEAD、准备前后状态、操作日志、结果和问题。使用assets/dev-workspace.template.json结构，所有占位符用实际值替换。独立检查未发生前review_status=PENDING，不能自签PASS。
12. 仅在全体准备完成后提交给dev-version-review；不要执行编译或改业务代码。输出建议DEV-01，不冒充工作流引擎已经放行。


## 资源及交付

读取[版本映射示例](assets/version-map.example.json)理解字段；示例未启用且不包含真实映射，不直接用于切换。
使用[工作区清单结构](assets/dev-workspace.template.json)生成或核对原工作区 `dev/<task_no>/DEV-00/dev-workspace.json`；配套 `dev-workspace.md` 和独立 `dev-workspace-review.md`。
JSON仅是跨节点文件契约，不是平台自动变量或引擎代码。
