---
name: requirements-spec
description: >
  把已完成并经过挑战的需求理解稿序列化为需求澄清文档 `requirements.md`，校验、归档，并在 intake 授权时把归档文件上传到需求单。
  仅在 Dev Hub intake 成文与上传步骤使用；不用于需求调查、业务裁决、建单或设计文档。
disable-model-invocation: true
---

# requirements-spec — 需求文档成文与格式校验

**你负责需求文档的表达与格式验证，不负责裁决需求。** 内容全部来自需求理解稿，模板只是序列化格式。过程工作稿写在 `.aegis/work/<需求编号>/requirements.md`；定稿校验全通过（退出码 0）后，对称归档最终产物到 `docs/requirements/<模块目录>/V<版本号>/<产品简称>-需求规格说明书-<需求编号>-<功能简述>.md`（`docs/` 下零过程文件）。

## 步骤

1. **确认输入。** 调用方传入需求理解稿绝对路径。运行 `python3 "<requirements-spec 绝对路径>/scripts/check_understanding.py" "<理解稿绝对路径>"`。退出码非 0 时报告 `UNDERSTANDING_MISSING`，把输出原样交回调用方补调查。
2. **取骨架。** 运行 `python3 "<requirements-spec 绝对路径>/scripts/render_skeleton.py" "<理解稿绝对路径>" "<.aegis/work/<需求编号>/requirements.md 绝对路径>"`，在 `.aegis/` 过程目录生成章节骨架（禁止把过程草稿写进 `docs/`）。`> 填写说明` 是写作指引，`【填写…】` 是待填内容，定稿前都要清除。
3. **序列化。** 把理解稿映射到模板章节：
   - 头部「目标版本」只填 **version-baseline** 解析出的唯一基线 Version。需求挂接了增量、补丁或其他 Version 时，不把它们写入该字段。基线无法唯一确定时停止成文，交回调用方按 version-baseline 报告阻塞。
   - 每条 BR／FR／EX／API 在行内写明出处 `期望-N` 或 `Q-n`（理解稿中业务期望按顺序编号）；AC 引用 BR／FR／EX；第 12 章 Q 与理解稿疑点一一对应。
   - 理解稿里没有的内容不为填栏新增。条件章节没有内容时按模板写“不涉及：<依据>”。
   - 映射时发现理解稿有缺口（规则无依据、验收不可观测、疑点漏裁），停止成文，把缺口交回调用方补调查，不在文档里推测补齐。
4. **校验。** 运行 `python3 "<requirements-spec 绝对路径>/scripts/check_requirements.py" "<requirements.md 绝对路径>"`。退出码 1：按输出逐条修正重跑（`REQUIREMENTS_FORMAT_INVALID`）。退出码 3：格式通过但存在“待确认（阻塞）”（`REQUIREMENTS_HAS_BLOCKING_QUESTION`）。退出码 2：文件不可读。再运行 `python3 "<requirements-spec 绝对路径>/scripts/check_trace.py" "<requirements.md 绝对路径>" "<理解稿绝对路径>"`，退出码 1 按输出补出处或回到调查。退出码 0 仅表示结构与出处检查通过，不证明业务正确。只在诊断实际校验异常时读取本技能的脚本源码。写入 `requirements.md` 时，项目 hook `guard.py` 还会校验理解稿与成文内容，未通过即拒绝写入，按拒绝原因补齐后重写。
5. **归档与交接。** 仅当 `check_understanding.py`、`check_requirements.py`、`check_trace.py` 退出码均为 `0`（无“待确认（阻塞）”）时，运行归档脚本输出最终规范文档到 `docs/requirements/`：

   ```bash
   python3 "<requirements-spec 绝对路径>/scripts/archive_requirements.py" \
     --source "<.aegis 下 requirements.md 绝对路径>" \
     --understanding "<.aegis 下 understanding.md 绝对路径>" \
     --project-dir "<项目根目录>" \
     --product "<产品简称>" \
     --summary "<功能简述>"
   ```

   （若 `--version` 或头部「目标版本」含模块前缀如 `XBRL6.5V202503.03.009`，可自动解析 `<模块目录>` 与 `V<版本号>`；否则可显式传 `--module`、`--version`。）若 `check_requirements.py` 退出码为 `3`（阻塞），草稿保留在 `.aegis/work/`，不写入 `docs/`。记录工作稿与 `docs/requirements/` 最终产物的绝对路径与 SHA-256，交回调用方。
6. **上传。** 仅在 intake 授权上传且第 5 步归档成功时执行。上传前再读需求单 `files[]`，并确认归档文件 SHA-256 仍等于第 5 步摘要。已有同规范文件名则下载并比对摘要，一致则复用。否则用既有 Markdown 上传脚本，按需求编号上传到需求单。普通 MCP JSON 调用不支持 multipart，不得直接传本地路径。上传后回读附件归属、文件名、ID 与存储路径，下载并与本地摘要比对。超时或结果未知先回查附件，不盲目重传。平台拒绝 `.md` 时报告附件未完成，不改传其他格式。

   ```bash
   python3 "<design-plan-writeback 绝对路径>/scripts/upload_markdown_attachment.py" \
     --project-dir "<项目根目录>" \
     --story-number "<需求编号>" \
     --file "<docs/requirements/.../产品简称-需求规格说明书-需求编号-功能简述.md 绝对路径>"
   ```
