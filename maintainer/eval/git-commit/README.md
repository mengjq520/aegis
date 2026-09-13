# git-commit 测评

维护者专用。全局约定见 [`../README.md`](../README.md)。

## 三层门禁

| 层级    | 内容                                    | 命令                      |
| ------- | --------------------------------------- | ------------------------- |
| L1 契约 | harness + `test_git_commit_contract.py` | 见下方                    |
| L2 规则 | 离线 policy exam（9 case，无模型）      | `test_git_commit_eval.py` |
| L3 行为 | Live agent-skill-eval（22 断言，CDS）   | `live/run-agent-eval.sh`  |

**发布签字最低要求**：L1 + L2 全绿；L3 **full** 在当前 skill hash 上全绿（见 `reports/`）。

## 报告

| 日期       | 迭代        | 结论                                                                            |
| ---------- | ----------- | ------------------------------------------------------------------------------- |
| 2026-09-12 | iteration-4 | [20260912-iteration-4.md](reports/20260912-iteration-4.md) — **通过，建议发布** |

## 快速复现

```bash
python3 skills/scripts/aegis_harness.py validate
python3 -m unittest discover -s maintainer/eval/tests -p 'test_git_commit*.py' -v

bash maintainer/eval/git-commit/live/run-agent-eval.sh \
  .aegis/runs/evaluations/git-commit-cds-static <iteration> full
```
