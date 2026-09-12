# dev-workitem 测评

维护者专用。全局约定见 [`../README.md`](../README.md)。

## 三层门禁

| 层级    | 内容                                  | 命令                     |
| ------- | ------------------------------------- | ------------------------ |
| L1 契约 | harness + 结构/整合测试               | 见下方「快速复现」       |
| L2 规则 | 离线路由 exam（9 case，无模型）       | 含在 L1 的 unittest 中   |
| L3 行为 | Live agent-skill-eval（24 断言，CDS） | `live/run-agent-eval.sh` |

**发布签字最低要求**：L1 + L2 全绿；L3 **full** 在当前 skill hash 上全绿（见 `reports/` 最新报告）。

## 目录

`offline/` · `live/` · `reports/` — 布局见 [`../README.md`](../README.md)。

## 快速复现

```bash
# L1 + L2
python3 skills/scripts/aegis_harness.py validate
python3 -m unittest discover -s maintainer/eval/tests -p 'test_dev_workitem*.py' -v

# L3 full（发布签字，~$3.5 / 9 case）
bash maintainer/eval/dev-workitem/live/run-agent-eval.sh \
  .aegis/runs/evaluations/dev-workitem-cds-static <iteration> full

# L3 smoke（日常，3 case，~$1.1）
bash maintainer/eval/dev-workitem/live/run-agent-eval.sh \
  .aegis/runs/evaluations/dev-workitem-cds-static <iteration> smoke

# 仅变更 Skill / eval 时（默认 smoke）
bash maintainer/eval/run-live-changed.sh origin/main <iteration> smoke

# 查看报告
agent-skill-eval report \
  --workspace .aegis/runs/evaluations/dev-workitem-cds-static/dev-workitem-workspace \
  --iteration <iteration>
```

Live 环境变量见 `live/agent-env.example.sh`；本地覆盖复制为 `live/agent-env.local.sh`（勿提交）。

## Live 成本控制

| 机制                        | 配置位置                             | 说明                                   |
| --------------------------- | ------------------------------------ | -------------------------------------- |
| validate + doctor           | `run-agent-eval.sh` 跑前自动执行     | 避免空跑                               |
| `--no-baseline`             | 已启用                               | 不跑 without-skill 对照                |
| token / cost 预算           | `live/defaults.json` + env           | 单 case 超 80k tokens 或 $0.60 则 fail |
| smoke tier                  | 第 3 参 `smoke` 或 `AEGIS_EVAL_TIER` | 3 代表 case，非发布签字                |
| changed-only                | `../run-live-changed.sh`             | git diff 映射到 skill runner           |
| 去掉 force_skill_invocation | `evals/evals.json`                   | trigger 已在 iteration-7 证明          |

## Live 运行注意

- 跑前进程数建议 `< 5000`（`ps -U "$USER" | wc -l`）
- wrapper 优先 `claude-profile deepseek`（与 `cds` 一致）
- 默认模型：`claude-code=deepseek-flash`

## 报告

| 日期       | 迭代        | 结论                                                                            |
| ---------- | ----------- | ------------------------------------------------------------------------------- |
| 2026-09-12 | iteration-7 | [20260912-iteration-7.md](reports/20260912-iteration-7.md) — **通过，建议发布** |
