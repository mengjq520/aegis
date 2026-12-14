---
name: design-plan-writeback
description: >
  将已完成并定稿的方案设计写回 Dev Hub 当前任务的“设计方案”字段，并把完整设计 Markdown 原文件作为方案附件上传，
  分别回读确认。用于正式 Dev Hub 设计任务的方案产出完成、设计字段回填或设计交付收尾；设计尚未定稿、任务编号不明确
  或用户只要求本地草稿时不写入。
disable-model-invocation: true
---

# design-plan-writeback — 回填 Dev Hub 设计方案

## 调用边界

由 `aegis-mode` 在 Dev Hub 正式设计任务的设计成果定稿后、离开方案设计阶段前调用。纯本地草稿或非 Dev Hub 任务不触发。
本 Skill 只负责把最终设计写回任务字段并上传对应 Markdown 原文件，不重新设计、不转换设计类型、不生成 Word，也不完成或关闭任务。

## 步骤

1. **核对写回任务。** `get_task_info` 确认任务编号与上下文一致，且是承载本次设计的 Dev Hub 任务。设计产物不必由该任务编号对应的单次运行生成。
2. **取得设计来源。** 收到 `recovery_manifest` 时，重新核对 `target_task_number`、需求编号、来源关联、文件存在性与摘要，目标或摘要不匹配的清单不接受。未收到时按同一需求建立候选集：
   - `get_task_info`、`get_story_info` 取关联需求与技术产品编号，`get_task_list(req_num, tproduct_id, page_size=60)` 不传 `types`，从第 1 页读到末页（有总数则按总数；否则读到不足 60 条，恰好 60 条继续，空页结束），按任务编号去重，再逐个 `get_task_info` 核实关联同一需求。
   - 只在这些任务的运行记录、附件与交付目录里找产物；从附件恢复时用 `get_file_download_url(file_path)` 下载并核对正文与元数据。
   - 查询失败回报 `MCP_UNAVAILABLE`；关联键缺失或分页取不全回报 `DESIGN_SOURCE_NOT_FOUND`，不用标题相似度替代关联。
3. **选定有效来源。** 有效性与候选排序遵循 **principle-authority-order**。`requirements.md` 与权威需求逐项比对，无效者在清单中标 `INVALID` 并排除。候选设计文件核对关联、范围、验收、目标版本、完整性与定稿状态。以定稿状态和 supersede 关系选最近有效版本；状态相同且无 supersede 关系时才按定稿时间排序，不以运行编号后缀或修改时间单独认定。唯一可判定时自动采用，不让用户选。无有效来源回报 `DESIGN_SOURCE_NOT_FOUND`；权威需求无法裁定的关键冲突回报 `DESIGN_SOURCE_CONFLICT`。
4. **冻结正文快照。** 读取选定 Markdown 一次，得到 `resolved_design_content`，并记录 `resolved_source_task_number`、`resolved_source_run_id`（可得时）、`resolved_markdown_path`、`resolved_requirement_id`、`resolved_requirement_path`、`target_task_number`、`target_version`、`validity_evidence`、`sha256`。快照是唯一写入来源：传入的 `design_content` 与它不同时以快照为准，字段与附件必须同一份内容。文件缺失或不可读回报 `MARKDOWN_MISSING`；仍有未决设计选择回报 `DESIGN_NOT_FINAL`。
5. **确认字段现值。** 读取“设计方案”字段（MCP 参数 `design_description`）。`update_task_info` 的说明没有写明该字段受 `append_update` 控制，不能假定 `append_update: false` 会覆盖。
   - 为空：可写入。
   - 与定稿完全一致：回报已一致，不写。
   - 已有不同内容：回报 `OVERWRITE_SEMANTICS_UNVERIFIED` 并停止，不追加、不清空、不覆盖。覆盖语义经受控真实调用确认后才可覆盖。
6. **写入字段。** 只传 `task_nums` 与 `design_description`（及已确认适用的更新方式），不附带状态、优先级、负责人等其他字段。写入前确认正文完整，不擅自删减。
7. **回读字段。** `get_task_info` 检查字段存在、完整且与快照一致。结果未知先再查，不重复更新，仍未知回报 `WRITEBACK_RESULT_UNKNOWN`；不一致回报 `READBACK_MISMATCH`。
8. **上传附件。** 上传前确认文件 SHA-256 仍等于快照摘要。先查任务附件列表：已有同名附件则下载并比对摘要，一致复用；不一致或没有则用本 Skill 的 `scripts/upload_markdown_attachment.py` 走 multipart `upload_file`（`object_type=5`，`file_type=2`）。普通 MCP JSON 调用不支持 multipart，不得直接传本地路径。工具说明仅列出图片支持，Markdown 上传属待平台验证。上传后回读附件归属、文件名、ID／存储路径，下载并与本地摘要比对。超时或未知先回查附件，不盲目重传；平台拒绝 `.md` 时保留字段结果并回报附件未完成，不改传其他格式。
9. **交接。** 字段与附件均通过输出 `READY`；字段成功、附件未通过输出 `PARTIAL`；任务或字段无法确认输出 `BLOCKED`。调用方在完整交付通过后才可进入后续阶段。

上传命令：

```bash
python3 "${SKILL_DIR}/scripts/upload_markdown_attachment.py" \
  --project-dir "<项目根目录>" \
  --task-number "<已核实任务编号>" \
  --file "<定稿 Markdown 绝对路径>"
```

脚本只在当前进程环境或既有项目 MCP 配置中读取认证，不把密钥写进参数、文件或输出。只有回查附件记录、下载可访问性
以及文件 SHA-256 都与本地文件匹配时，附件步骤才算通过。

## MCP 操作

| 目的 | Dev Hub MCP | 核验重点 |
| --- | --- | --- |
| 确认任务与来源关联 | `get_task_info`、`get_story_info`、`get_task_list` | 当前任务与权威需求关联；按需求编号／技术产品编号查询并取完候选任务分页，再逐项核实关联 |
| 回填字段 | `update_task_info` | `task_nums`、`design_description`；覆盖语义未确认时只写空字段 |
| 回读字段 | `get_task_info` | 设计方案完整性与正文一致性 |
| 上传 Markdown 附件 | 本 Skill 的 `upload_markdown_attachment.py` | multipart `upload_file`，任务对象类型 `5`，方案附件类型 `2` |
| 回查附件 | `get_task_info`、`get_file_download_url` | 任务归属、附件元数据、下载内容摘要 |

## 回报

回报当前写回任务编号、设计来源运行编号及路径、字段回读结果、Markdown 附件名称与 ID、下载／摘要核验结果，以及 `READY`、`PARTIAL` 或 `BLOCKED`。字段更新回执或上传回执本身都不等于完成。

## 门禁

写入前运行 `python3 <repo>/scripts/gate/check_manifest.py <recovery_manifest.json> --require-design`，并对将要回填的正文运行 `check_evidence.py <正文文件> --for-write`。退出码非 0 不写入。写入后回读字段并回查附件，见 **principle-verify-around-writes**。
