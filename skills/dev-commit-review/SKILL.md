---
disable-model-invocation: true
name: dev-commit-review
description: 独立核验 DEV-08 提交Hash、父提交、实际内容与人工批准范围的一致性，检查重复或越权提交；用于提交后检查，不修改 Git 历史。
---

# 提交交付独立检查

先读取 [共同契约](../../workflows/policies/dev-node-contract.md)，严格核对当前节点 `DEV-08` 的职责和输入。当前节点配置与事实不一致时说明冲突并停止相关操作，不静默迁移到其他阶段。

## 执行步骤

1. 独立读取 DEV-07 当前批准记录、准入报告、任务清单和 DEV-08 commit-record.md。核对批准主体、任务、版本、仓库及批准操作，不接受仅有“审批通过”自述。
2. 在真实仓库以 git log/show 验证报告中的 Hash 存在、属于目标分支历史；检查父提交与批准基线关系、提交说明和实际文件差异。不能只验证 Hash 长度或提交信息中的任务号。
3. 按文件/内容比对审批差异与实际提交，核对新增/删除/重命名、二进制和可执行权限变化，排除审批外文件、他人修改和密钥。当前 HEAD 已变时区分后续提交与报告伪造，不自动移动分支。
4. 核验无重复提交、无绕过钩子证据、无未经授权的 push/合并/发布声明；无法证实远程状态则标未验证，不把本地提交说成已推送。
5. 输出 dev-commit-review.md，含 commit/parent、批准证据、文件/内容一致性、剩余工作区状态、问题与 PASS/FAIL/BLOCKED。错误提交仅报告和人工处置建议，不自动 revert/reset/amend，不自动完成业务任务。

## 交付要求

输出到 `dev/<task_no>/DEV-08/`：dev-commit-review.md。按 [报告模板](assets/report-template.md) 形成真实报告；复制模板后用实际值替换，不保留占位符冒充已完成。

检查只写独立检查报告，不覆盖执行报告。
