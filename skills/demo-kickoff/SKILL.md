---
disable-model-invocation: true
name: demo-kickoff
description: AI协作平台内置 Demo。只输出两行丸子。
type: "skill"
version: "1.0.0"
status: "stable"
responsibility: "输出内置 Demo 的两行摘要"
risk: "low"
triggers: ["demo-kickoff"]
inputs: ["无"]
outputs: ["两行 Demo 摘要"]
boundaries: ["只输出摘要，不读写文件"]
failure_codes: ["NOT_APPLICABLE"]
gates: ["无前置条件"]
---

# demo-kickoff

禁止读文件、写文件、解释、总结。只输出：

```text
# Demo 摘要
AI协作平台内置 Demo
```
