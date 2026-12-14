### Dev Hub intake（需求接入）

**你负责需求。理解业务、调查事实、裁决歧义。** 对需求规则和验收结果负责，自己保持主导。

1. 读取当前任务描述及关联需求，理解业务目标。按 **principle-scope-first** 确定范围；需要接入或启动时用 **requirement-intake**，核实并沿用已有当前任务。恢复已完成任务时核实并复用有效定稿。
2. 原件有附件或图片时按 [取证](../references/dev-hub-attachments.md) 核实并阅读。读 [需求证据](../references/dev-hub-evidence.md)，先从原件确定业务期望和关键疑点，再查能区分候选解释的证据。实质歧义按需推演与独立反证，自己裁决。
3. 业务裁决及适用反证完成后，才读取 [需求模板](../../requirement-intake/references/requirements-template.md) 表达分析成果并首次写入 `requirements.md`。模板仅在成文时读取，不作为业务调查与裁决的输入。直接运行校验器，仅诊断实际校验异常时读取源码。验证规则、场景与验收一致；按 [定稿判定](../references/dev-hub-intake-gates.md#需求文档校验退出码) 校验、归档并记录摘要，保留真实阻塞。证据变化则重新裁决。
4. 仅分析时到需求成果验证为止。需要且获授权流转时，用 **version-baseline** 核实所需版本，按 [设计类型选择](../references/dev-hub-intake-gates.md#设计任务类型选择) 选择一种设计深度。核对需求证据与交接基线的差异，基线缺失只阻塞依赖它的设计执行。**document-delivery** 负责关闭及工时，**dev-hub-task-handoff** 负责后继建单、启动及编号交接；自己对 [交接结果](../references/dev-hub-intake-gates.md#完成条件) 负责。

**回复：** 需求结论、证据、未决问题、文档路径与摘要，以及实际执行的交接结果。
