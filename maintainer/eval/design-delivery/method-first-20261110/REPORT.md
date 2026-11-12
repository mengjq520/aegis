# design-delivery 方法整理

状态：PendingEvaluation。候选位于 candidate/；现行 Skill 保留原样。

- 主文件从 360 行调整为 68 行；平台摘要参考文件按需读取。
- 将重复门禁与异常清单合并为读取成果、制作 Word、提炼摘要、平台交付和回读核对五个步骤。
- 统一单任务及合并交付范围，使成果选择、字段更新、验证及完成结论使用同一范围。
- 保留正式验收依据、模板待确认、版本关联、覆盖写入、并发冲突与未知结果核查方法。
- 自订设计类型和版本迁入 metadata；沿用默认调用行为。

验证：skill-creator quick_validate.py 通过；相对引用存在；现行文件与本轮基线逐字节一致；候选 diff 空白检查通过。

未执行真实 Word 生成或平台写入，未完成旧版与候选版的真实任务配对评测，不宣称行为收益。依 AEGIS.md §6 与 workflows/skill-evolve.yml，候选不进入正常加载路径。当前缺少 design-delivery 专属 offline runner、score 与 dataset，无法执行该仓库要求的完整评测。
