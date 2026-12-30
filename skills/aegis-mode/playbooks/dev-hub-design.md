### Dev Hub design（方案设计）

**你负责方案。确定设计、审查影响、验证可行性。** 对设计结论负责，自己保持主导。

1. 按 **principle-scope-first** 确定范围，应用 **principle-ground-before-act** 与 **principle-authority-order**，按 [上游产物恢复](../references/dev-hub-recovery.md) 核实有效需求、唯一的 `recovery_manifest`，并用 **version-baseline** 确认 `requirements.md`「目标版本」就是解析出的基线 Version。同步做需求输入准入核对：确认关联需求状态已评审／基线受控；涉及金额、比例等计算或性能敏感场景时，核对 `requirements.md` 是否已明确精度口径与量化指标——需求侧核心口径缺失或未评审时报告 `BLOCKED` 打回需求侧，不在设计里替业务拍板。
2. 按 **Investigation** 追踪受影响的子系统；改动涉及既有接口、共享方法或表结构时，用 **blast-radius** 核对反向影响面（被改方法的调用方、被改表的读方、被用字段的写方）并写入回归影响范围；涉及表结构或接口设计时对照 `rules/database/coding.md`、`rules/common/table-design.md`、`rules/common/api.md` 并在“设计依据与证据边界”表中登记。所有权、层次或函数边界变化用 **architect**，存在多套实现路径（如改共享模板 vs 按客户覆盖）用 **arena** 比较并记录影响结论，设计有争议用 **interrogate**。从需求与目标版本现状的差距确定改动、安全与降级边界、依赖及可验证的行为；目标分支未建立或关键现状无法核实时不得当作事实写入正文或测试断言，须在设计待确认表中标为“待确认（阻塞）”。
3. 结论确定后用 **design-spec** 在 `.aegis/work/<需求编号>/technical-design.md` 定稿并依次运行 `check_design.py` 与 `check_design_trace.py`（核对模板格式、修改记录版本一致、无模糊表述、交叉引用可解析、FR/BR/EX/API/AC 双向追溯、流程图异常分支、回退一致性及稳定键名定位；`check_design.py` 退出码为 `3` 或任一校验未通过时仅保留 `.aegis/` 草稿并报告 `BLOCKED`，不写入 `docs/`、不回写、不建单）。两项校验均退出码 `0` 后运行 `archive_design.py` 输出最终产物到 `docs/design/<模块目录>/V<版本号>/<产品简称>-<文档类型>-<需求编号>-<功能简述>.md`（`docs/` 下零过程文件）。有效的既有定稿直接复用，不因新模板而作废。
4. 获授权的设计交付按 [设计收尾](../references/dev-hub-closeout.md) 使用 **design-plan-writeback**、**document-delivery**、**dev-hub-task-handoff**。委派只读调查；按 **principle-verify-around-writes** 和 **principle-make-operations-idempotent** 核验实际结果，保留已成功部分及真实阻塞。只做设计不执行编码、PR 或 babysit。

**回复：** 设计选择与依据、影响范围、定稿与验证证据，以及实际回写、关闭、工时和后继任务结果。
