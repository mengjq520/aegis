---
name: design-spec
description: 按已确认的设计类型渲染和校验 technical-design.md。
disable-model-invocation: true
---

# design-spec

在设计分析定案后读取对应的一份模板。执行 `python3 scripts/check_design.py "<technical-design.md 绝对路径>" --type <任务详情核实的102或103或106>`。退出码 0 才可定稿，1 修正格式，2 核对文件和类型，3 阻塞。

调用前按需读取 [参数与结果契约](references/contract.md)。脚本路径相对本技能目录。
