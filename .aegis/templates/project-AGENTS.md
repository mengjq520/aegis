# Project Agent Rules

> 本目录 `AGENTS.md`（与 CLAUDE.md 同级）
> 跨工具公共规则。框架 `CLAUDE.md` 通过 `@AGENTS.md` 导入。

## What this repo is

<!-- 一段话：系统做什么 -->

## What this repo is NOT

<!-- 明确不做的事 -->

## Commands

| 操作     | 命令                                  |
| -------- | ------------------------------------- |
| 构建     | `<!-- mvn package / gradle build -->` |
| 测试     | `<!-- mvn test / gradle test -->`     |
| Lint     | `<!-- 如有 -->`                       |
| 本地启动 | `<!-- 如有 -->`                       |

## Architecture boundaries

<!-- 按项目实际填写 -->

- API / Controller：只做入参校验与响应封装。
- Service：业务编排与事务边界。
- Repository / DAO：只做数据访问。

## Scope control

- 改动超出任务涉及模块前，先说明原因。
- 修改公共 API 契约前先确认。

## Verification

- 无命令输出、测试结果或 diff 证据，不算完成。

## Sensitive paths

<!-- 项目特有高风险路径 -->

- 生产配置、数据库脚本、特殊编码文件（如 GBK XML）
