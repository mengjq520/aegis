---
name: requirement-intake
description: 核实或建立正式需求接入任务，返回其身份和实际状态。
disable-model-invocation: true
---

# requirement-intake

接入节点专用。按回读确定当前任务或唯一可复用的 104。无匹配时只在正式授权下建单。创建与启动分开核验，按领域门禁分别使用 intake 和 start。返回完整任务描述、来源、编号、前后状态及回执。

调用前按需读取 [参数与结果契约](references/contract.md)。脚本路径相对本技能目录。
