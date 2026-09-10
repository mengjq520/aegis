# Skill Evolution Train Rollouts

配合 `workflows/skill-evaluation.md` 的 train split 批量 rollout。Raw 轨迹落在
`.aegis/runs/raw/evolutions/<evolution-id>/iter-<k>/cases/<case-id>/`（业务仓前缀 `.claude/`）。

## 目录结构

```text
.aegis/runs/raw/evolutions/proposal-001/
  manifest.json                 # evolution 元数据（一次创建，不可覆盖）
  iter-001/
    manifest.json               # 本轮 iteration（不可覆盖）
    cases/
      learn-001/
        trace.jsonl             # Hook append-only
        outcome.json            # 评分后一次性写入
        manifest.json
      learn-002/
        ...
  iter-002/
    ...
```

`evolution-id` 建议与 `.aegis/runs/evaluations/<proposal-id>/` 同名，便于 Wiki / eval 对账。

## 1. 初始化 evolution

```bash
python3 workflows/scripts/aegis_trace.py evolution-init \
  --runs-dir .aegis/runs \
  --evolution-id proposal-001 \
  --target wiki-maintain \
  --dataset-id login-bug-fix \
  --dataset-version 2026-09-10-v1
```

## 2. 开启 iteration（train split）

```bash
python3 workflows/scripts/aegis_trace.py iteration-init \
  --runs-dir .aegis/runs \
  --evolution-id proposal-001 \
  --iteration 1 \
  --split train \
  --skill-version sha256:baseline-or-candidate \
  --cases learn-001,learn-002,learn-003
```

同一 `iter-<k>` 已存在则拒绝覆盖；下一轮用 `--iteration 2`。

## 3. 逐 case 执行 rollout

每个 case 前导出路由环境变量（Hook 会把 tool / prompt 写入对应 trace）：

```bash
eval "$(bash workflows/scripts/aegis-evolution-case.sh proposal-001 1 learn-001)"
python3 workflows/scripts/aegis_trace.py resolve-context --runs-dir .aegis/runs
# 在此会话内执行任务；Inference Agent 仍禁止读 Wiki
```

case 结束后记录 outcome（不可覆盖）：

```bash
python3 workflows/scripts/aegis_trace.py case-outcome \
  --runs-dir .aegis/runs \
  --evolution-id proposal-001 \
  --iteration 1 \
  --case-id learn-001 \
  --success false \
  --prediction "null pointer" \
  --ground-truth "missing auth header"
```

## 4. 编译 Wiki 与提案 Skill

- train 轨迹：`wiki-maintain` 按需 Read `iter-001/cases/*/trace.jsonl` 与 `outcome.json`
- 提案 Skill：`add-capability` 读 Wiki + raw traces，仍走 validation gating
- validation / holdout：新开 `--split validation|holdout` 的 iteration，或沿用 `aegis-skill-eval.py compare`

## 环境变量优先级

| 变量                                                       | 作用                       |
| ---------------------------------------------------------- | -------------------------- |
| `AEGIS_EVOLUTION_ID` + `AEGIS_ITERATION` + `AEGIS_CASE_ID` | 写入 evolution raw（优先） |
| `AEGIS_TASK_ID` / 唯一 in-progress run record              | 写入任务 raw               |

三者同时存在时，evolution 路由优先；batch rollout 时建议 `unset AEGIS_TASK_ID`。

## 排查：Claude Code 下 raw 为空

1. **确认 settings 已注册 trace hooks**（`PostToolUse` → `post-tool-trace-capture`，`UserPromptSubmit` → `user-prompt-trace-capture`）。业务仓使用 `.claude/settings.json`，改后需**重启 Claude Code 会话**。
2. **同步 Hook 脚本**：新版 `post-tool-trace-capture.sh` 等必须在 `.claude/hooks/`（或框架源码 `hooks/`）存在；框架仓本地开发可 `rsync -a hooks/ .claude/hooks/`。
3. **必须有 trace 路由目标**（否则 Hook 静默跳过）：
   - 单任务：`.aegis/runs/<task_id>.md` 且可唯一解析（仅一条记录，或唯一 `| 任务状态 | EXECUTING |` / in-progress）；
   - 多条 run record 时：`export AEGIS_TASK_ID=<当前任务编号>`（与 write guard 共用）；
   - evolution：`export AEGIS_EVOLUTION_ID / AEGIS_ITERATION / AEGIS_CASE_ID`。
4. **诊断命令**：

```bash
python3 workflows/scripts/aegis_trace.py diagnose --runs-dir .aegis/runs
# 或业务仓
python3 .claude/workflows/scripts/aegis_trace.py diagnose --runs-dir .claude/.aegis/runs
```

5. **调试日志**：`export AEGIS_TRACE_DEBUG=1` 后复现，查看 `.aegis/runs/raw/_capture.log`。

## 5. 自动 rollout harness

数据集格式见 `workflows/scripts/fixtures/evolution-dataset.example.json`：

```json
{
  "schema_version": 1,
  "dataset_id": "demo-task-family",
  "dataset_version": "2026-09-10-v1",
  "target": "demo-skill",
  "cases": [
    {
      "id": "learn-001",
      "split": "train",
      "prompt": "任务描述",
      "ground_truth": "期望结果",
      "verify": { "command": "bash scripts/verify-learn-001.sh", "cwd": "." }
    }
  ]
}
```

### sync：初始化 iteration + 写入 case input

```bash
python3 workflows/scripts/aegis_evolution_rollout.py sync \
  --runs-dir .aegis/runs \
  --dataset datasets/demo.json \
  --evolution-id proposal-001 \
  --iteration 1 \
  --split train \
  --skill-version sha256:baseline
```

每个 case 会生成不可覆盖的 `input.json`（含 prompt / ground_truth / verify）。

### 半自动：逐 case 驱动 Agent

```bash
python3 workflows/scripts/aegis_evolution_rollout.py next \
  --runs-dir .aegis/runs --evolution-id proposal-001 --iteration 1

eval "$(python3 workflows/scripts/aegis_evolution_rollout.py env \
  --runs-dir .aegis/runs --evolution-id proposal-001 --iteration 1 --case-id learn-001)"
# 在本会话执行 $AEGIS_CASE_PROMPT；Hook 写入 trace.jsonl

python3 workflows/scripts/aegis_evolution_rollout.py verify-case \
  --runs-dir .aegis/runs --evolution-id proposal-001 --iteration 1 --case-id learn-001
```

### 自动：runner + verify

```bash
python3 workflows/scripts/aegis_evolution_rollout.py run-batch \
  --runs-dir .aegis/runs \
  --evolution-id proposal-001 \
  --iteration 1 \
  --runner 'echo "agent executes: $AEGIS_CASE_PROMPT"'
```

仅补跑 verify（Agent 已手动执行完）：

```bash
python3 workflows/scripts/aegis_evolution_rollout.py run-batch \
  --runs-dir .aegis/runs \
  --evolution-id proposal-001 \
  --iteration 1 \
  --verify-only
```

### 导出 eval 结果

```bash
python3 workflows/scripts/aegis_evolution_rollout.py export-eval \
  --runs-dir .aegis/runs \
  --dataset datasets/demo.json \
  --evolution-id proposal-001 \
  --iteration 2 \
  --split validation \
  --target demo-skill \
  --skill-version sha256:candidate \
  --model exact-model-version \
  --environment frozen-env \
  --budget frozen-budget \
  --output .aegis/runs/evaluations/proposal-001/candidate.json
```

再按 `workflows/skill-evaluation.md` 执行 `aegis-skill-eval.py compare`。
