---
disable-model-invocation: true
name: requirements-review
version: 1.1
description: "REQ-02 企业金融需求歧义与冲突深度扫描。对照需求基线、验收标准、原始需求和适用规范，识别术语、规则、计算口径、数据、时间、状态、异常、接口及验收冲突；管理证据可信度、误判风险、问题严重程度和澄清闭环，生成 open-questions.md。只分析和提出澄清，不擅自裁决业务口径、不修改已评审需求基线、不代替人工审批。"
---

# requirements-review

REQ-02。只写 `open-questions.md`。不改 `requirements.md`、`acceptance.md`、原始需求和已审批规范。不选定哪条口径正确，不代替人工审批。

## 输入

先读 `requirements.md`、`acceptance.md` 和本次原始需求。`task_no`、`task_story_no`、`product_no`、`modify_version`、`work_space` 必须是实际值。缺 `requirements.md` 或任务身份对不上：BLOCKED。其他材料缺失就继续，并写下没覆盖的范围。完整边界和变量表在 `references/inputs.md`，核对输入时再读。

## 步骤

1. 核对身份，确认文件真实可读。
2. 建来源清单。字段和可信度读 `references/evidence.md`。
3. 把复合需求拆成原子规则，保留原编号和位置，不改原意。
4. 至少交叉比对：需求基线对原始需求、需求对验收、需求对正式规范、同一规则的不同章节。
5. 按原子项里出现的主题，只读 `references/dimensions.md` 的对应小节。出现投资限制、持仓、估值、净值、事中监控或监管报表时，再读 `references/finance.md` 的对应小节。
6. 先排除范围、版本、有效期和来源效力差异，再定问题类型。分类、严重程度、去重和澄清问句读 `references/judgment.md`。
7. 按 `references/open-questions.md` 写入 `open-questions.md`，再从真实路径回读。

没有证据的差异标 NEEDS_CONFIRMATION，不写成已确认冲突。
