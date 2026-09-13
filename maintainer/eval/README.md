# Skill 测评（唯一入口）

**所有** Skill 测评的定义、执行脚本、签字报告、测评测试，只在此处。

禁止在 `skills/<name>/eval/`、`workflows/eval/`、`workflows/scripts/fixtures/*-pilot/` 另建第二套。

## 标准布局

每个 Skill 一个目录：

```
maintainer/eval/<skill-name>/
├── README.md           # 本 Skill 测评说明（可选）
├── reports/            # 签字报告（Git 跟踪）
├── offline/            # 离线路由/compile exam（必选，供 CI + skill-evolve）
│   ├── runner.py
│   ├── score.py
│   └── dataset.json
├── live/               # Live agent-skill-eval（可选，维护者签字）
└── pilot/              # evolution 夹具（可选，仅框架域试点）
```

## 三层门禁

| 层级    | 位置                                  | CI                              |
| ------- | ------------------------------------- | ------------------------------- |
| L1 契约 | `skills/` manifest + harness validate | ✅                              |
| L2 离线 | `<skill>/offline/`                    | ✅ via `maintainer/eval/tests/` |
| L3 Live | `<skill>/live/`                       | 维护者本地（CDS）               |

原始 Live 轨迹：`.aegis/runs/evaluations/`（gitignore）。

## Live 成本控制

agent-skill-eval 自带 validate / doctor / budget / smoke / changed-only；Aegis 在 `live/run-agent-eval.sh` 与 `run-live-changed.sh` 中接好。

| 场景              | 命令                                      | 成本量级 |
| ----------------- | ----------------------------------------- | -------- |
| 日常 MR           | L1 + L2（CI）                             | $0       |
| 改 Skill 后快速验 | `run-live-changed.sh origin/main 1 smoke` | ~$1      |
| 发布签字          | `<skill>/live/run-agent-eval.sh … full`   | ~$3.5    |

`run-all --changed-only` 要求 skill 与 evals 同目录；本仓 `skills/` 与 `maintainer/eval/` 分离，故用 `run-live-changed.sh` 做 git diff 映射。

## 测试

```bash
python3 -m unittest discover -s maintainer/eval/tests -p 'test_*.py' -v
```

## 已登记 Skill

| Skill           | 离线 | Live | Pilot |
| --------------- | ---- | ---- | ----- |
| `dev-workitem`  | ✅   | ✅   | —     |
| `git-commit`    | ✅   | ✅   | —     |
| `wiki-maintain` | ✅   | ✅   | ✅    |
