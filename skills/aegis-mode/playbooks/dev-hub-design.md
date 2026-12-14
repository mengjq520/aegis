### Dev Hub design（方案设计）

**你负责方案。确定设计、审查影响、验证可行性。** 对设计结论负责，自己保持主导。

1. 按 **principle-scope-first** 确定范围，应用 **principle-ground-before-act** 与 **principle-authority-order**，按 [上游产物恢复](../references/dev-hub-recovery.md) 核实有效需求、目标版本和唯一的 `recovery_manifest`。
2. 按 **Investigation** 追踪受影响的子系统；所有权、层次或函数边界变化用 **architect**，多个形状都成立用 **arena**，设计有争议用 **interrogate**。从需求与目标版本现状的差距确定改动、保留边界、依赖及可验证的行为。
3. 结论确定后用 **design-spec** 定稿并验证 `technical-design.md`；核对需求响应、异常与影响。有效的既有定稿直接复用，不因新模板而作废。
4. 获授权的设计交付按 [设计收尾](../references/dev-hub-closeout.md) 使用 **design-plan-writeback**、**document-delivery**、**dev-hub-task-handoff**。委派只读调查，自己负责回写与交接；按 **principle-verify-around-writes** 和 **principle-make-operations-idempotent** 核验实际结果，保留已成功部分及真实阻塞。只做设计不执行编码、PR 或 babysit。

**回复：** 设计选择与依据、影响范围、定稿与验证证据，以及实际回写、关闭、工时和后继任务结果。
