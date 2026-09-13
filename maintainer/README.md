# Maintainer

框架维护者专用目录。**不**随 `aegis-sync-claude.sh` 同步到业务仓；**不**进入 Skill 发布包。

一线开发帮助手册在 [`docs/`](../docs/)（同样不随 Agent 加载；架构师在外部渠道发布链接即可）。

## 职责

存放「评完再发布」与 Hook 回归的门禁资产。

| 子目录                    | 职责                                                      |
| ------------------------- | --------------------------------------------------------- |
| `eval/`                   | 全部 Skill 测评：用例、脚本、报告、测评测试               |
| `hooks-tests/`            | Hook 回归脚本与人工 dry-run 清单（维护者 / CI，非运行时） |
| `workflow-scripts-tests/` | `workflows/scripts/*.py` 单元测试（维护者 / CI，不同步）  |

业务运行时能力在 `skills/`；任务编排 in `workflows/`；Hook 实现在 `hooks/`（仅 `*.sh` 运行时脚本）。上述 maintainer 资产均**不得**再混入 Skill 或 Hook 运行时目录。
