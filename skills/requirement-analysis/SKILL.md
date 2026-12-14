---
name: requirement-analysis
description: >-
  根据需求、关联需求、当前任务描述、处理意见、设计备注及附件分析业务变化，生成或修订 requirements.md。
  用于需求分析与澄清；不负责建单、启动、关闭、工时或技术设计。
---

# Requirement Analysis

任务确定交付边界，需求确定业务目标。仅分析与澄清；Dev Hub 只读，唯一交付物 requirements.md。

**先确定业务期望，再调查实现差距。** 代码、字典、数据库现状只证明现状，不得扩大、缩小或替代原始需求；可实现性不等于业务确认。

## 原始证据

从实际工作区根目录执行 `python3 "<本 Skill 绝对路径>/scripts/extract_story_images.py" --details --compact --task-number <当前任务编号> --save-dir "<工作区内证据目录>"`（仅需求时传 --story-num；两者均已知可同时传入）。按 coverage、detail_receipt、images 核实原始详情及一层直接关联，逐张打开图片及相关附件。未扫描记录使用原始回包补录，保留 coverage_receipt；不要用管道掩盖退出码。Windows 按已安装解释器使用 python 或 py -3。[证据获取](references/evidence.md)用于处理缺口。

## 业务分析

原始证据读完即读[业务推演与裁决](references/reasoning.md)，先在会话内提炼业务期望、排除项、来源性质与实质疑点；不先搜旧稿、调查全量源码或填文档。

按疑点自主补证：业务口径及缺失评审正文查权威原件、Knowledge/SVN；数据契约查正式规范，必要时只读 Database MCP；确需实现证据才读 [version-baseline](../version-baseline/SKILL.md)，复杂关系按 [graph-query](../graph-query/SKILL.md) 查询。能改变裁决才继续，未查、无命中、失败分别说明。复杂计算、分类、隔离等实质歧义用最小反例和现有只读反证。缺证会改变结果则阻塞，不以技术范围外或可逆实现作默认依据。

## 交付

按业务推演参考末尾的模板定稿；反证尚未裁决时不写成稿。现状与业务期望分别表达；已确认、推断、假设、阻塞就地标记，依赖与摘要一致。保留未决实质阻塞，不阻断无关分析。

从工作区根目录执行 `python3 "<requirement-analysis 绝对路径>/scripts/check_requirements.py" "<requirements.md 绝对路径>" --evidence-receipt "<coverage_receipt>"`（补录覆盖回执可重复传入）。格式修正不改变证据性质，业务结论变动重新裁决。原有执行回报记录原件及补证结果、反证结论或限制、路径/SHA-256/退出码及业务阻塞；未执行如实说明。格式通过不等于业务正确或就绪。不新增记录、节点或门禁。
