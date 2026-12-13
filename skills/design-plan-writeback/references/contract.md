# 设计写入

仅允许已确认的 102、103、106。design_description 取清单中原始正文，不能删节。字段相同则复用，不同且非空时必须有受控覆盖语义证据，否则报 OVERWRITE_SEMANTICS_UNVERIFIED。append_update=false 本身不能证明覆盖语义。只传 task_nums、design_description 和经核实的更新方式。回读不一致报 READBACK_MISMATCH。

附件使用同一快照，先查同名文件并下载核对。multipart 上传能力以实际响应和下载回查为准，普通 MCP JSON 不能携带文件。拒绝 Markdown 不改传其他格式。未知结果先回查，禁止盲目重传。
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
