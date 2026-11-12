# 从 Skill 移出的内容与归属

此文件是维护说明，不属于候选 Skill 的运行内容。

| 内容 | 归属与处理 |
| --- | --- |
| 权限、业务写入、审批、独立审查、发布与评测政策 | AEGIS.md 已有规范，Skill 不重复 |
| 平台查询、任务类型与状态校验、启动、失败回读、回填 | 外层 dev-workitem／Workflow；沿用上一版 integration 候选 |
| 文件路径与冲突判定 | 现有 design_output_path.py 执行，Skill 仅描述调用步骤 |
| 设计事实与假设、证据标示、批准状态表达 | 建议归入按需加载的设计专题 rule；不放进 description 或专业步骤中重复规定 |
| Aegis 自订目录与治理字段 | 若工具确实需要，使用独立清单或官方 metadata 映射；本次不为迁就旧工具重新加入 |

正式启用前需同步 AEGIS Asset Contracts 与 aegis_harness 的旧字段要求。当前不改所有 Skill，不扩大为全仓迁移。
