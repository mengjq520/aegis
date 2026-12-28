### Dev Hub intake（需求接入）

**你负责需求。理解业务、调查事实、裁决歧义。** 对需求结论负责，文档只是最后的表达，自己保持主导。

1. **确定任务。** 按 **principle-scope-first** 确定范围；需要接入或启动时用 **requirement-intake**，核实并沿用已有当前任务。恢复已完成任务时核实并复用有效定稿，直接到第 5 步验证。
2. **复述目标。** 读当前任务描述与关联需求原件；原件有附件或图片时按 [取证](../references/dev-hub-attachments.md) 核实并阅读。按 **in-your-own-words** 写出：要解决的业务问题、受影响的对象和角色、做成后什么变得可观测。复述写不出或与原件对不上的地方，就是第一个疑点。
3. **建立理解。** 读 [需求证据](../references/dev-hub-understanding.md)。点名业务对象、状态、动作、规则和例外；每个疑点列出候选解释和能区分它们的最小输入，再查能裁决的证据。成果写入需求理解稿 `.aegis/work/<需求编号>/understanding.md`，按 [理解稿格式](../references/dev-hub-understanding.md#理解稿格式) 写：用业务语言，不按任何文档章节组织；每条业务期望带来源，没有来源的挂成疑点。
4. **挑战理解。** 实质歧义按 [推演与反证](../references/dev-hub-understanding.md#推演与反证) 委派独立反证，简报不传理解稿和当前裁决；返回结果由你对照理解稿。反证改变依据时回到第 3 步重判。把反证方式与结果记入疑点。`check_understanding.py` 退出码 0，理解才算完成。
5. **成文。** 用 **requirements-spec** 在 `.aegis/work/<需求编号>/requirements.md` 把理解稿序列化并校验。成文时发现的缺口回到第 3 步补调查，不在文档里补。按 [定稿判定](../references/dev-hub-intake-gates.md#需求文档校验退出码) 校验均为退出码 `0` 时，通过 `archive_requirements.py` 输出最终产物到 `docs/requirements/<模块目录>/V<版本号>/<产品简称>-需求规格说明书-<需求编号>-<功能简述>.md` 并记录摘要；存在阻塞（退出码 `3`）时仅保留 `.aegis/` 草稿，不写入 `docs/`。证据变化则重新裁决。
6. **交接。** 仅分析时到需求成果验证为止。需要且获授权流转时，用 **version-baseline** 核实所需版本，按 [设计类型选择](../references/dev-hub-intake-gates.md#设计任务类型选择) 选择一种设计深度。核对需求证据与交接基线的差异，基线缺失只阻塞依赖它的设计执行。**document-delivery** 负责关闭及工时，**dev-hub-task-handoff** 负责后继建单、启动及编号交接；自己对 [交接结果](../references/dev-hub-intake-gates.md#完成条件) 负责。

**回复：** 先给业务结论（复述的目标、关键裁决及依据、阻塞问题），再给理解稿与需求文档路径及摘要，最后是实际执行的交接结果。
