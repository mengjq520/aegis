---
name: requirements-spec
description: >
  把已完成并经过挑战的需求理解稿序列化为 Dev Hub 需求分析（104）的 `requirements.md`，并校验格式。
  仅在 Dev Hub intake 成文步骤使用；不用于需求调查、业务裁决、建单或设计文档。
disable-model-invocation: true
---

# requirements-spec — 需求文档成文与格式校验

**你负责需求文档的表达与格式验证，不负责裁决需求。** 内容全部来自需求理解稿，模板只是序列化格式。

## 步骤

1. **确认输入。** 调用方传入需求理解稿绝对路径。运行 `python3 "<requirements-spec 绝对路径>/scripts/check_understanding.py" "<理解稿绝对路径>"`。退出码非 0 时报告 `UNDERSTANDING_MISSING`，把输出原样交回调用方补调查。
2. **取骨架。** 运行 `python3 "<requirements-spec 绝对路径>/scripts/render_skeleton.py" "<理解稿绝对路径>" "<requirements.md 绝对路径>"`，在目标路径生成章节骨架。`> 填写说明` 是写作指引，`【填写…】` 是待填内容，定稿前都要清除。
3. **序列化。** 把理解稿映射到模板章节：
   - 每条 BR／FR／EX／API 在行内写明出处 `期望-N` 或 `Q-n`（理解稿中业务期望按顺序编号）；AC 引用 BR／FR／EX；第 12 章 Q 与理解稿疑点一一对应。
   - 理解稿里没有的内容不为填栏新增。条件章节没有内容时按模板写“不涉及：<依据>”。
   - 映射时发现理解稿有缺口（规则无依据、验收不可观测、疑点漏裁），停止成文，把缺口交回调用方补调查，不在文档里推测补齐。
4. **校验。** 运行 `python3 "<requirements-spec 绝对路径>/scripts/check_requirements.py" "<requirements.md 绝对路径>"`。退出码 1：按输出逐条修正重跑（`REQUIREMENTS_FORMAT_INVALID`）。退出码 3：格式通过但存在“待确认（阻塞）”（`REQUIREMENTS_HAS_BLOCKING_QUESTION`）。退出码 2：文件不可读。再运行 `python3 "<requirements-spec 绝对路径>/scripts/check_trace.py" "<requirements.md 绝对路径>" "<理解稿绝对路径>"`，退出码 1 按输出补出处或回到调查。退出码 0 仅表示结构与出处检查通过，不证明业务正确。只在诊断实际校验异常时读取本技能的脚本源码。写入 `requirements.md` 时，项目 hook `requirements_gate.py` 还会校验理解稿与成文内容，未通过即拒绝写入，按拒绝原因补齐后重写。
5. **交接。** 记录 `requirements.md` 绝对路径与 SHA-256，交回调用方归档。
