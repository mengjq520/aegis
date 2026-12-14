---
name: requirement-analysis
description: >-
  根据需求、关联需求、当前任务描述、处理意见、设计备注及附件分析业务变化，生成或修订 requirements.md。
  用于需求分析与澄清；不负责建单、启动、关闭、工时或技术设计。
---

# Requirement Analysis

## 目标与边界

任务确定交付边界，需求确定业务目标。形成可追溯、可验证的业务契约。纯分析只读 Dev Hub；唯一交付物 requirements.md。

## 分析

从实际工作区根目录运行 `python3 "<本 Skill 绝对路径>/scripts/extract_story_images.py" --details --task-number <当前任务编号> --save-dir "<工作区内证据目录>"`（需求号已知可加 --story-num；仅需求时单传需求号）。程序读取显式任务的 story_nums、design_task_numbers，去重并获取一层直接关联，不递归；无需人工选关联编号。查看 coverage、details 与 images（长回包按 detail_receipt 读取），逐张 Read file 提炼文字、表格、关系及正文差异。按[证据获取参考](references/evidence.md)读取附件。缺失按实际记录；取证不等于采信，区分原始事实与派生结论，再分析；新分析不先搜索旧稿。

原始事实与疑点形成后，复杂计算、分类、多来源、客户隔离或实质歧义即读[业务推演参考](references/reasoning.md)，用最小反例指导补证，适用时启动独立反证，不等成稿。未决业务疑点先查适用知识原件；需源码先读 [version-baseline](../version-baseline/SKILL.md) 只读契约。复杂调用链、历史文档分别读 [graph-query](../graph-query/SKILL.md)、[svn-query](../svn-query/SKILL.md) 后查询。

**裁决：** 按 [业务影响裁决](../principle-decide-by-business-impact/SKILL.md) 判定已确认、待确认（阻塞）或默认采用。

## 交付

反证完成并裁决，或实际委派不可用且已自检降级后，才加载[需求模板](references/requirements-template.md)并定稿；待返回的反证不算完成。不阻断无关分析。实现现状及基线在第10章登记证据编号，业务章节引用编号；第12章裁决同步所有依赖 BR/FR/EX/AC/Q，摘要与正文一致。

直接运行 `python3 "<requirement-analysis 绝对路径>/scripts/check_requirements.py" "<requirements.md 绝对路径>"`，修正结构时保留证据原始来源和性质；代码出处迁入第10章，不换成业务出处。业务结论变动须重新裁决。现有执行回报记录任务/关联需求、原件与适用补证结果、反证裁决及限制、路径/SHA-256、退出码和业务阻塞；未执行如实说明。格式通过不等于证据真实或业务就绪。不新增记录、节点或门禁。
