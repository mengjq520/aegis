---
name: requirement-analysis
description: >-
  根据需求、关联需求、当前任务描述、处理意见、设计备注及附件分析业务变化，生成或修订 requirements.md。
  用于需求分析与澄清；不负责建单、启动、关闭、工时或技术设计。
---

# Requirement Analysis

任务确定交付边界，需求确定业务目标。仅分析与澄清；Dev Hub 只读，唯一交付物 requirements.md。

## 事实与疑点

从实际工作区根目录执行 `python3 "<本 Skill 绝对路径>/scripts/extract_story_images.py" --details --compact --task-number <当前任务编号> --save-dir "<工作区内证据目录>"`（仅需求时传 --story-num；两者均已知可同时传入）。按 coverage、detail_receipt、images 核实原始详情及一层直接关联；逐张打开图片及相关附件。未扫描记录使用原始回包补录，保留 coverage_receipt；不要用管道掩盖退出码。按[证据获取](references/evidence.md)处理缺口。先从原件确定业务期望及未决疑点（候选解释、区分结果、缺失依据）；重新分析不读取旧需求稿正文。Windows 按已安装解释器使用 python 或 py -3。

## 分析与裁决

按疑点选择能区分候选解释的来源，见[证据获取](references/evidence.md)。复杂计算、分类、多来源、客户隔离或实质歧义用[业务推演](references/reasoning.md)，调查与反证各自解决有区别的疑点。按[业务影响原则](../principle-decide-by-business-impact/SKILL.md)裁决，只传播真实依赖。证据足以裁定或适用来源已穷尽即结束该疑点；未裁定的实质差异保留阻塞。

## 表达与交付

裁决与适用反证结束（实际不可用则自检并说明）后，用最终状态读取[需求模板](references/requirements-template.md)并成文。已确认、推断、假设和阻塞按证据性质就地表达；第10章登记实现证据及基线，第12章与受影响条目一致。业务仍未决时保留阻塞，不中止无关分析。

从工作区根目录直接执行 `python3 "<requirement-analysis 绝对路径>/scripts/check_requirements.py" "<requirements.md 绝对路径>" --evidence-receipt "<coverage_receipt>"`（补录的覆盖回执可重复传入）。直接执行校验器；仅为诊断实际校验异常时读取源码。格式修正不改变证据性质；新证据推翻结论时重新裁决。使用原有执行回报记录任务/关联需求、原件和适用补证结果、反证裁决或限制、产物路径/SHA-256/退出码及业务阻塞。格式通过不代表语义真实或业务就绪。不新增记录、节点或门禁。
