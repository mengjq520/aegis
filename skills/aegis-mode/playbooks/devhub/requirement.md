**输入** 当前任务或故事、需求范围与目标版本。
**输出** requirements.md、绝对路径、SHA-256、校验结果和阻塞项。
**授权范围** 默认只读平台并生成本地文档。仅明确接入或完整交付可建单、启动。
**完成条件** 文档通过校验并列明未决项。仅分析到此为止，有业务阻塞不得交接。

1. 读取任务完整描述及来源、主需求和关联需求。正式接入按 `../../../requirement-intake/SKILL.md` 核实当前任务。缺单才查重，分别执行 gate before/after intake、start。完成态仅恢复，不重启。
2. 按需用 `../../../version-baseline/SKILL.md` 查目标 ref。缺基线继续独立业务分析，禁止用其他版本认定目标实现。
3. 调用 `../../../requirement-analysis/SKILL.md`，核原件、补查知识、按疑点反证。逐项核对触发、现状、目标、边界和可观察结果。修订后重新校验和计算摘要。
4. 记录格式结果与第 12 章阻塞项。进入交接前按 ../../references/devhub/gates.md 登记需求清单并执行 gate before requirement。关键事实未决时报告 BLOCKED，保留文档，不关闭、不记工时、不创建后继。
