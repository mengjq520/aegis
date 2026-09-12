# wiki-maintain 试点数据集

- 问题域：从冻结轨迹摘录编译 `skill_refs`（`wiki-maintain` 的可离线子问题）
- 样本性质：**框架域真实资产名**，不是业务仓历史任务，不得计入业务收益
- 规模：20 例；按任务族划分 split，同源改写不跨 split
- 评分：工作区 `output.json` 与评分器比较；推理输入不含答案
- 冻结：`dataset.json` + 本清单

## 划分

| 族       | split      | 案例            |
| -------- | ---------- | --------------- |
| inbox    | train      | learn-001..004  |
| git      | train      | learn-005..007  |
| wiki     | train      | learn-008..012  |
| graph    | validation | check-001..004  |
| review   | holdout    | unseen-001..003 |
| grilling | holdout    | unseen-004      |

排除：需要 MCP/生产写入的 `dev-workitem mode=backfill` 完整回填、Apollo 配置。隐私：仅用公开 Skill 名，无用户对话原文。
