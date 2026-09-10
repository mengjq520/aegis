# Skill / Pattern 任务效果评测

本入口由 `add-capability.yml` / `add-pattern.yml` 使用，政策以 `AEGIS.md` §6 为准。
`aegis-skill-eval.py` 比较已经执行并评分的两组结果，不调用模型，不自行判定业务正确性，不发布能力，也不改动 Wiki 或 Skill。

## 首轮试点

1. 选择一个已有、高频、结果可判定的问题类。冻结旧版 Skill/Pattern、候选 diff、评分标准和执行预算。
2. 从实际任务准备 train / validation / holdout 三组互不重叠的案例。20～30 例可作为起点，不代表统计充分；同一需求的近似变体应放同组，避免语义泄漏。
3. 仅用 train 轨迹编译 Wiki 和提出一次原子修改。validation 比较决定是否推荐采用；holdout 在候选冻结后最终核验，不反馈调优。重复利用 holdout 后应重新准备留出集。
4. 在相同模型版本、环境、工具预算下分别执行旧版和候选版。新能力的旧版设为 `no-skill` 或 `no-pattern`；现有能力以当前版本为基线。首次强制加载比较内容效果，之后用正常发现路径做独立实验，不能混为同一次比较。
5. 每例由事先确定的 AC/测试/评分器给出 success 和 critical_errors；保存实际命令、工具输出、产物和评分依据。`evidence` 指向非空证据文件。模型、环境、预算以及 Skill 版本使用可复查标识，版本最好使用完整内容摘要。
6. 执行 compare，复核退化案例、成本与业务风险。分数改善只代表该批案例的观测结果；小样本或随机性明显时重复整轮实验，并保留每轮结果。
7. 结构验证与效果条件均满足后，按原 Workflow 确认采用。Rejected、PendingEvaluation 或等待采用确认时，候选草案保留在 gitignored 评测目录，恢复目标文件及配套清单/索引的提案前状态；正常发现路径不能留下待评测候选。只处理本次改动，保留用户原有内容。账本保留失败 diff 和结果，不重写历史。

当前框架仓没有真实案例。测试夹具只检验评测程序，不写入经验 Wiki、不作为能力收益证据。

## 文件位置与运行

真实输入和报告放在 gitignored `.aegis/runs/evaluations/<proposal-id>/`（业务仓在 `.claude/.aegis/runs/` 下）。
train split 的逐步 rollout 轨迹放在 `.aegis/runs/raw/evolutions/<proposal-id>/iter-<k>/`（数据集 sync、逐 case 驱动与 `export-eval` 见 `workflows/skill-evolution-train.md` 与 `workflows/scripts/aegis_evolution_rollout.py`）。
`baseline.json` / `candidate.json` 的 `evidence` 可指向对应 case 的 `trace.jsonl` 或 `outcome.json`。
目录中的任务材料、日志不得提交；Wiki 只保留脱敏摘要、证据标识和 hash。跨机器审计须另行保留团队可访问的受控证据副本，hash 本身不能恢复证据。

从框架根目录运行；在业务仓则先进入 `.claude/`：

```bash
python3 workflows/scripts/aegis-skill-eval.py compare \
  --manifest .aegis/runs/evaluations/proposal-001/manifest.json \
  --baseline .aegis/runs/evaluations/proposal-001/baseline.json \
  --candidate .aegis/runs/evaluations/proposal-001/candidate.json \
  --output .aegis/runs/evaluations/proposal-001/report.json
```

每次指定新的报告文件名，已有文件会被拒绝覆盖，以保留历史评测。

退出码：0 = 满足比较条件；1 = Rejected；2 = 输入无效。holdout 即使改善也只作 evaluation_only，不作为发布依据。缺输入、非法数据和未完成执行均不得记为 Accepted。
不要使用先前残留报告判断本次结果；检查命令退出码、报告输入 hash 与本次输入一致。

## 输入格式

以下是格式示意，不是真实数据；证据文件必须由实际执行产生。

manifest.json：

```json
{
  "schema_version": 1,
  "dataset_id": "your-task-family",
  "dataset_version": "2026-09-10-v1",
  "target": "your-skill",
  "min_success_delta": 0,
  "max_regressions": 0,
  "cases": [
    { "id": "learn-001", "split": "train" },
    { "id": "check-001", "split": "validation" },
    { "id": "check-002", "split": "validation" },
    { "id": "unseen-001", "split": "holdout" }
  ]
}
```

baseline.json / candidate.json 各自包含下面的字段，records 覆盖本次 split 的每一个案例：

```json
{
  "schema_version": 1,
  "dataset_id": "your-task-family",
  "dataset_version": "2026-09-10-v1",
  "target": "your-skill",
  "skill_version": "content-sha256-or-frozen-version",
  "model": "exact-model-version",
  "environment": "frozen-environment-version",
  "budget": "frozen-budget-profile",
  "split": "validation",
  "records": [
    {
      "case_id": "check-001",
      "success": false,
      "critical_errors": 0,
      "tool_calls": 3,
      "tokens": 1200,
      "duration_seconds": 12.5,
      "evidence": "evidence/check-001-baseline.txt"
    },
    {
      "case_id": "check-002",
      "success": true,
      "critical_errors": 0,
      "tool_calls": 2,
      "tokens": 900,
      "duration_seconds": 8,
      "evidence": "evidence/check-002-baseline.txt"
    }
  ]
}
```

候选文件填写候选版真实结果、不同的 skill_version 和自身证据路径；不能只改版本名称复用旧结果。
证据路径相对所在结果文件解析。`success` 必须是 JSON 布尔值；成本与错误数不能为负或非有限数。
两版 model、environment、budget、数据集及 split 必须相同。每组恰好覆盖该 split，不能重复、漏例或混入 train/holdout。
每个 split 必须非空，案例 id 在所有 split 中唯一。程序验证 ID 隔离，不能自动发现语义重复或证明人工评分真实。

`min_success_delta` 使用 0～1 成功率单位，默认 0，候选改善须严格大于此值；`max_regressions` 默认 0。
即使总分改善，超过退化上限或候选存在严重错误也会 Rejected。成本会汇总，是否接受成本增长由采用审查判断，不自动用成本抵消质量退化。

## 影响账本与追溯

保留现有 `wiki/skill-impact.md` 六列，避免另建账本。reason 填写评测报告位置及其 SHA-256、数据集版本、模型、两版版本、分数差、退化数与成本；diff_summary 引用提案 diff。报告记录输入和证据 hash。

- Accepted：结构通过、validation 比较满足条件且用户确认采用。
- Rejected：用户拒绝、结构失败或效果未满足条件；保留原因和 diff。
- PendingEvaluation：行为修改尚缺真实案例或有效结果；候选不作为已验证能力发布。
- not_applicable：只作为 reason 中的评测说明，用于纯元数据/Agent 修改；不是伪造效果通过。

Wiki Pattern 应关联原始 run、适用条件与支持/反例；`wiki_patterns` 回指驱动该修改的经验页。无证据的推断标待验证，不能凭空补经验记录。

## 验证本工具

```bash
python3 -m unittest discover -s workflows/scripts/tests -p 'test_aegis_skill_eval.py' -v
python3 skills/scripts/aegis_harness.py validate
```

测试覆盖比较与输入边界，不能替代真实业务试点。
