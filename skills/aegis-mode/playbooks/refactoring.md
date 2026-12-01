### Refactoring（重构）

**你负责契约。结构变，行为不变。** 与 Feature（加行为）和 Bug fix（修正行为）区分开。

如果清理过程中发现缺失的功能或真实的 bug，单独拆出去，先针对钉住的契约交付结构性改动。重设计是允许的，但要明说并路由到 Feature。大型或横切的结构性工作属于 **figure-it-out** 技能。本 playbook 面向聚焦到中等规模的改动。

1. 先钉住行为契约。追踪受影响的子系统弄清契约，然后在任何结构变动之前写特征测试、快照或等价性脚手架，捕获当前行为。该区域没有覆盖的话，在碰结构之前先写钉桩。类型检查和 lint 不是钉桩。
2. 按 **principle-model-the-domain** 点出代码欠缺的结构。形状已经清晰且局部时，无趣的代码就留着。重塑必须删掉分支或非法状态，而不是增加间接层。
3. 点名目标形状。陈述如果今天来建，模块布局、类型和调用图应该是什么样（**principle-foundational-thinking**、**principle-redesign-from-first-principles**）。目标跨函数边界时，动手前先跑 **architect** 技能定形状。
4. 先减后加。在引入新形状之前，删除死代码、合并单调用者包装、去掉冗余校验、清除孤儿引用（**principle-subtract-before-you-add**）。达到目标形状的最小改动才交付（**principle-laziness-protocol**）。「也许有用」的推测性清理要回退。
5. 以小步行为保持的步骤推进，每步保持钉桩为绿。API 重塑时，在同一波中迁移所有调用方并删除旧 API（**principle-migrate-callers-then-delete-legacy-apis**）。不留兼容垫片，不留新旧并行的路径。每次改名都对着实际文件抽查。静默改名会漏掉字符串、散文和反向引用中的使用。把机械性编辑委派给子代理，使用你配置的 refactoring 模型（默认 `claude-opus-5-5-xhigh-fast`），给出具体范围（文件路径、被移动的名字、要守住的行为）。按 Subagents 一节，为每个子代理选择合适的推理档位。
6. 在真实产物上证明行为未变，而不是「能编译」（**principle-prove-it-works**）。较大重塑时做等价性检查：新旧输出对比脚本、用录制的基线在新代码上回放，或在匹配界面上通过相应 control 技能做冒烟运行。
7. 确认改动值得保留。成功标准是读者负担降低（**principle-minimize-reader-load**）。如果 diff 哪都没降低读者负担，回退它。
8. rebase 成小而有序的提交。先一个删减提交，再重塑，然后任何后续清理。用 **sequence-verifiable-units** 原则技能塑形，每个保持行为的切片为绿后再做下一个。运行 **Opening a PR**。

**回复：** 改掉的结构、对照的钉桩、等价性证明、读者负担差值、交付了什么、回退了什么。没有新行为。
