---
name: artifact-recovery
description: 设计、回填或交接缺少有效上游快照时，恢复需求或设计定稿。
disable-model-invocation: true
---

# 恢复交付物

1. 回读任务和需求，核对类型、关联需求、目标版本和技术产品。用 `get_task_list(req_num=需求号, tproduct_id=技术产品编号, page_num=页码, page_size=60)` 查询，不传 types。读至末页，无总页数时读至不足 60 条。按任务号去重并逐单回查。分页不完整时报告缺口。
2. 按 [采信依据](../principle-ground-before-act/SKILL.md) 定位候选。附件用 `get_file_download_url(file_path=附件路径)` 取得原文。来源冲突时读 [权威顺序](../principle-authority-order/SKILL.md)。
3. 按 [唯一来源](../principle-one-source/SKILL.md) 选定当前节点需要的正文。按 [清单格式](../dev-hub-task-handoff/references/gates.md#清单) 返回 recovery_manifest，包含路径、原始字节摘要、有效性依据和排除原因。无法裁定时保留候选及缺口。
