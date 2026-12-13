**输入** 已确认的设计任务和唯一 recovery_manifest。
**输出** 方案字段与附件的独立回读证据。
**授权范围** 仅更新设计方案与上传同一份 Markdown。
**完成条件** 字段全文与下载附件均匹配定稿摘要，才返回 READY。

1. 按 ../../references/devhub/sources.md 恢复并冻结正文。读取 `../../../design-plan-writeback/SKILL.md` 及当前字段，已有不同值且覆盖语义未核实则停止。
2. 执行 gate before writeback。相同正文复用，否则只更新方案字段。重新读取全文并执行 gate after writeback。
3. 检查同名附件并下载比对。执行 gate before upload。缺少相符快照才用上传脚本。回查归属、文件名、文件 ID 及下载摘要，执行 gate after upload。
4. 字段成功而附件未确认报 PARTIAL。结果未知先查询，不能重复写入或替换格式。
