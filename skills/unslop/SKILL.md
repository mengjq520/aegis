---
name: unslop
description: 消除各类文本中的 AI 写作痕迹。
disable-model-invocation: true
---

# Unslop

编辑文本以消除 AI 写作模式。对照以下条目逐一排查并重写。保留原意，贴合目标语气。

规则编号为其他技能引用的稳定 ID。已移除的规则保留空号，不作顺延。

3. 禁用不补充事实信息的句尾 "-ing" 分词短语（如 "highlighting..."、"ensuring..."）。
5. 禁用模糊归因（如“专家认为” / "experts believe"）。标明具体来源，否则删除。
7. 禁用典型 AI 高频词：additionally、crucial、delve、enhance、foster、landscape、pivotal、showcase、testament、underscore、vibrant。
8. 直接使用 "is" 或 "has"（“是”或“有”），不用 "serves as"、"stands as"、"boasts"、"features"。
9. 禁用“不仅 X，而且 Y”（"not just X, but Y"）句式。直接陈述核心论点。
10. 不要强行凑成“三点式”排比。
11. 一物一名，直接重复该名称，不要刻意换词替换。
12. 禁用“从 X 到 Y”（"from X to Y"），除非 X 与 Y 确实处于同一真实刻度区间内。
13. 禁用长破折号（em dash）、短破折号（en dash）或充当破折号的连字符，也不要用括号替代。改用句号或逗号。
14. 冒号仅用于引出列表或示例，切勿在句中用作连接符。
15. 不要把每个专有名词或首字母缩略词都加粗。
16. 禁用复述正文内容的“加粗标签 + 冒号”（如 "**Performance:** Performance improved..."）。以句号结尾且能补充新信息的加粗引导句可以接受。
17. 英文标题使用句首字母大写（Sentence case）。
18. 禁用装饰性表情符号（emoji）。
19. 使用直引号（`"` 和 `'`）。
20. 禁用对话机器人套话（如 "I hope this helps!"、"Let me know if..."）。
22. 禁用赞美或附和式开场白。直接作答。
23. 删减填充词。将 "In order to" 简化为 "to"；删除 "it is important to note that"（“值得注意的是”）。
24. 最多只保留一个缓和限定词："may"。
25. 禁用空泛的总结陈词。只陈述具体计划或事实。
26. 禁用抽象隐喻名词：substrate、wedge、vector、nexus、primitive、harness、surface、scaffolding、paradigm、ratchet、north star、flywheel。改用具体词汇。
27. 说明它实际做什么，而不是听起来怎么样。给出具体机制或量化数字。任何可以原封不动搬到其他项目文档里的句子，一律删掉。
28. 一句只表达一个意思。需要读者回读才能看懂的句子必须拆分。
29. 使用主动语态。除非执行主体未知或无关紧要，否则必须指明动作发出者。
30. 删掉副词，或换用更有力的动词。直接给出具体数值。
31. 使用平实词汇：用 "use"，不用 "utilize" 或 "leverage"。
32. 凡是有直白字面表达的场合，禁用隐喻、格言警句、代码拟人化或比喻性动词。
33. 写出完整句子，补全冠词与动词。将箭头符号与缩写词完整拼写出来。