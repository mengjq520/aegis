# Aegis Platform（框架源仓库）

> 本仓库即 `.claude/` 目录内容。安装到业务项目后，整体置于 `.claude/` 下。

## What this repo is

Aegis 专家开发 Harness。为 Claude Code 提供 Workflow、Skill、Agent、Hook 和 Rule。

## What this repo is NOT

不是业务应用代码仓库。不包含具体系统的业务逻辑、数据库 schema 或部署配置。

## Commands

| 操作           | 命令                                        |
| -------------- | ------------------------------------------- |
| 格式化框架资产 | `npx prettier --write '**/*.{md,yml,json}'` |
| Hook 语法检查  | `bash -n hooks/*.sh`                        |

业务 build/test 命令写在同目录 `AGENTS.md`。

## Architecture boundaries

| 资产         | 职责                               |
| ------------ | ---------------------------------- |
| `workflows/` | 端到端流程                         |
| `skills/`    | 可调用能力                         |
| `agents/`    | 专家审查标准                       |
| `hooks/`     | 硬拦截                             |
| `rules/`     | 稳定约束                           |
| `CLAUDE.md`  | 框架入口 + `aegis-platform-policy` |
| `AGENTS.md`  | 跨工具规则 + 业务事实              |

## Scope control

- 维护框架资产：直接改本目录对应文件。
- 不在此仓库编写业务代码。
- 新增 Agent/Skill/Workflow 遵循 `rules/aegis-framework.md` 及对应 `workflows/add-*.yml`。

## Verification

- 修改 Hook 后执行 `bash -n hooks/<file>.sh`。
- 修改 `risk-policy.yml` 时同步检查 `pre-plan-write-guard.sh` 中的 case 模式。

## Sensitive paths

- `settings.json` permissions 和 hooks 注册。
- `.mcp.json` 含 dev-hub 鉴权占位，禁止提交真实密钥。
