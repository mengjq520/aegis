# wiki-maintain 测评

维护者专用。全局约定见 [`../README.md`](../README.md)。

## 三层门禁 + Pilot

| 层级     | 内容                                       | 命令                          |
| -------- | ------------------------------------------ | ----------------------------- |
| L1 契约  | harness + `test_wiki_maintain_contract.py` | 见下方                        |
| L2 编译  | 离线 compile exam（7 case，无模型）        | `test_wiki_maintain_eval.py`  |
| L2 Pilot | skill-refs 提取夹具（20 case）             | `test_wiki_maintain_pilot.py` |
| L3 行为  | Live agent-skill-eval（17 断言，CDS）      | `live/run-agent-eval.sh`      |

**发布签字最低要求**：L1 + L2 compile 全绿 + pilot 全绿；L3 **full** 在当前 skill hash 上全绿。

## 报告

| 日期       | 迭代        | 结论                                                                           |
| ---------- | ----------- | ------------------------------------------------------------------------------ |
| 2026-09-12 | iteration-2 | [20260912-iteration-2.md](reports/20260912-iteration-2.md) — **通过（draft）** |

## 目录

| 目录       | 用途                                                    |
| ---------- | ------------------------------------------------------- |
| `offline/` | compile pattern 离线路 exam（skill-evolve 任务考卷）    |
| `live/`    | Live 边界/门控行为签字                                  |
| `pilot/`   | 框架域 evolution 夹具（skill-refs 提取 + sandbox wiki） |

## 快速复现

```bash
python3 skills/scripts/aegis_harness.py validate
python3 -m unittest discover -s maintainer/eval/tests -p 'test_wiki_maintain*.py' -v

bash maintainer/eval/wiki-maintain/live/run-agent-eval.sh \
  .aegis/runs/evaluations/wiki-maintain-cds-static <iteration> full
```

Fixture defaults：`pilot/defaults.json`（`use_fixture=true` 时由 skill-evolve 使用）。
