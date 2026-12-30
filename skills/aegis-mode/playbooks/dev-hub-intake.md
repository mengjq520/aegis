### Dev Hub intake（需求接入）

**你负责需求。理解业务、调查事实、裁决歧义。** 对需求结论负责，文档只是最后的表达，自己保持主导。

本节点只做需求澄清，不新建、启动或关闭任务。

开始时先定路径。用户只提问、不要求需求文档的是**咨询**：做第 1–4 步后直接回答，不成文、不归档、不上传。其余走完整路径。完成判定见 [需求接入完成条件](../references/dev-hub-intake-gates.md#完成条件)，节点 `AI检查` 由 **requirement-exit-gate** 执行。

1. **确定需求。** 按 **principle-scope-first** 确定范围，用需求编号读取权威需求。无法确认需求存在或归属时停止。
2. **复述目标。** 读需求原件；原件有附件或图片时按 [取证](../references/dev-hub-attachments.md) 核实并阅读。按 **in-your-own-words** 写出：要解决的业务问题、受影响的对象和角色、做成后什么变得可观测。复述写不出或与原件对不上的地方，就是第一个疑点。
3. **建立理解。** 读 [需求证据](../references/dev-hub-understanding.md)。确定唯一基线 Version，需求挂接多个 Version 时只取基线；权威记录没有指明哪个是基线时记为阻塞疑点。要取证代码时按 **version-baseline** 只读核验目标提交。点名业务对象、状态、动作、规则和例外；每个疑点列出候选解释和能区分它们的最小输入，再查能裁决的证据，裁决不了且影响结论的记为阻塞。按 [理解稿格式](../references/dev-hub-understanding.md#理解稿格式) 写入 `.aegis/work/<需求编号>/understanding.md`：用业务语言，不按任何文档章节组织，没有来源的挂成疑点。
4. **挑战理解。** 实质歧义按 [推演与反证](../references/dev-hub-understanding.md#推演与反证) 委派独立反证，简报不传理解稿和当前裁决。返回结果由你对照理解稿，反证改变依据时回到第 3 步重判。`check_understanding.py` 退出码 0，理解才算完成。
5. **成文。** 用 **requirements-spec** 把理解稿序列化、校验并归档，头部「目标版本」只填第 3 步的基线 Version。成文时发现缺口回第 3 步补调查，不在文档里补。有阻塞时草稿只留在 `.aegis/work/`，不写入 `docs/`，节点报 `BLOCKED`，到此结束。证据变化则重新裁决。
6. **上传。** 用 **requirements-spec** 把归档文件上传到当前需求单。按 **principle-make-operations-idempotent**，已有同名且内容一致的附件就不重传。按 **principle-verify-around-writes** 回读，核对附件名与 SHA-256。结果未知时先回读，不直接重传；仍无法确认则报 `BLOCKED` 并保留归档文件。

**回复：** 先给业务结论（复述的目标、关键裁决及依据），再给阻塞问题及各自缺少的证据，然后是实际产出文件的路径及摘要。上传了才附回读证据。