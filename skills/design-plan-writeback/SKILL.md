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

1. **核对当前写回任务。** 调用 `get_task_info` 读取 `task_number` 的任务详情，确认任务编号与当前上下文一致，且任务确实是承载本次设计的 Dev Hub 任务。此任务是写回目标，不限定设计产物必须由该任务编号对应的单次运行生成。
2. **生成交付链候选集。** 若未收到有效 `recovery_manifest`，从当前任务详情读取关联需求编号与技术产品编号，并读取权威需求详情：调用 `get_task_info(task_number=<任务编号>)`、`get_story_info(story_num=<需求编号>)`，再调用 `get_task_list(req_num=<需求编号>, tproduct_id=<技术产品编号>, page_num=<页码>, page_size=60)`。不传 `types`，以免漏掉其他任务类型的前序产物。由第 1 页开始逐页读取；响应提供总页数／总条数时读到对应末页，否则持续请求下一页直至返回少于 60 条（恰好 60 条时继续请求，空页表示结束）。合并结果并按任务编号去重，再调用 `get_task_info(task_number=<候选任务编号>)` 核实每个候选与同一需求关联。若 Dev Hub 查询调用失败回报 `MCP_UNAVAILABLE`；若关联键仍缺失或分页无法取全回报 `DESIGN_SOURCE_NOT_FOUND`，不得用标题相似度替代关联。只在这些已核实任务对应的可访问运行记录、附件与项目交付目录中查找候选产物；从候选任务附件恢复文件时，按附件路径调用 `get_file_download_url(file_path=<附件路径>)`，下载后确认本地文件正文与候选元数据一致。收到 `recovery_manifest` 时，也要重新核对其中 `target_task_number`、需求编号、来源任务关联、文件存在性和摘要，不接受目标或摘要不匹配的清单。
3. **恢复并验证设计来源。** 将当前运行的 `requirements.md` 与权威需求逐项比对编号、范围、验收条件和目标版本。若空结论、占位、错任务／需求、错版本、关键范围或验收条件矛盾，则在 `recovery_manifest` 中将其标为 `INVALID` 并从后续设计上下文排除；不可用它作为设计或写回输入。对候选 `requirements.md`、`technical-design.md` 及其他任务来源设计文件，核对同一需求关联、范围、验收条件、目标版本、完整性和定稿状态，并排除未定稿或被后续有效版本取代者。按明确的定稿状态／有效状态和 supersede 关系选最近有效版本；只有在状态相同且没有 supersede 关系时才以产物定稿时间排序。不得用运行编号后缀或文件修改时间单独认定归属或有效性。可判定时自动采用唯一最新有效候选，不要求用户选择。没有有效来源时回报 `DESIGN_SOURCE_NOT_FOUND`；仍有关键事实冲突且权威需求无法裁定时回报 `DESIGN_SOURCE_CONFLICT`。
4. **冻结唯一正文快照。** 读取选定 Markdown 原文件一次，建立 `resolved_design_content`，并记录 `resolved_source_task_number`、`resolved_source_run_id`（可取得时）、`resolved_markdown_path`、`resolved_requirement_id`、`resolved_requirement_path`、`target_task_number`、`target_version`、`validity_evidence` 与 Markdown 的 `sha256`。此快照是唯一写入来源：若传入的 `design_content` 与恢复出的有效文件不同，以通过核验的来源文件为准并覆盖内存中的候选正文；不得出现字段写入采用一份内容、附件上传采用另一份内容。若文件缺失／不可读回报 `MARKDOWN_MISSING`；尚有未决设计选择时回报 `DESIGN_NOT_FINAL`。
5. **确认字段现值与写入语义。** 从任务详情读取当前“设计方案”字段。MCP 参数字段为 `design_description`。
   当前 `update_task_info` 工具说明没有明确列出 `design_description` 受 `append_update` 控制，因此不能假定
   `append_update: false` 一定覆盖该字段。若字段为空，可继续写入；若字段已与定稿内容完全一致，直接回报已一致；若字段已有
   不同内容，回报 `OVERWRITE_SEMANTICS_UNVERIFIED` 并停止，不追加、不清空、不覆盖。只有在该字段的覆盖语义已由受控真实调用确认后，
   才可按覆盖方式更新。写入前确认源正文完整，不擅自删减。
6. **更新任务。** 在字段为空或覆盖语义已确认时调用 `update_task_info`，仅传入 `task_nums`、`design_description`，
   以及已确认适用于该字段的更新方式。未确认前不得把 `append_update: false` 当成覆盖保证。不附带任务状态、优先级、负责人或其他字段。
7. **回读核验。** 调用 `get_task_info` 重新读取任务，检查设计方案字段存在、内容完整且与 `resolved_design_content` 一致。若 MCP 返回成功但回读失败，
   先再次查询，不重复更新；结果仍未知则回报 `WRITEBACK_RESULT_UNKNOWN`。回读不一致时回报 `READBACK_MISMATCH`。
8. **上传 Markdown 附件。** 使用 `resolved_markdown_path` 对应的原文件；写入前确认 SHA-256 仍等于快照摘要。先查当前任务附件列表。若已有同名附件，使用 `get_file_download_url` 取得下载地址并核对下载内容
   与本地 Markdown 的 SHA-256；一致则复用，不一致或查无附件时使用本 Skill 的 `scripts/upload_markdown_attachment.py` 通过
   Dev Hub `upload_file` multipart 入口上传，目标为当前任务（`object_type=5`，`file_type=2` 方案附件）。当前工具说明仅列出图片支持，
   所以 Markdown 上传能力仍属待平台验证候选。MCP 客户端对该工具的
   JSON 调用不支持 multipart；不得把本地路径直接传给普通 MCP 调用。脚本返回上传成功后，再读任务详情核对附件归属、文件名、
   文件 ID／存储路径，并用 `get_file_download_url` 下载后与本地摘要比对。超时或结果未知时先回查附件，不盲目重传；平台拒绝
   `.md` 文件时保留字段写入结果并回报附件未完成，不擅自改传其他格式。
9. **交接。** 字段回读与附件上传／回查都通过后输出 `READY`；字段成功但附件未通过时输出 `PARTIAL`；任务或字段无法确认时
   输出 `BLOCKED`。说明任务编号、字段结果、附件名、附件 ID／可访问性和摘要核对结果；完整交付通过后调用方才可进入后续阶段。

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
