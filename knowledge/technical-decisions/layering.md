# 分层约定：WEB / FUNCAREA / BUSAREA / MIDAREA

## 边界与职责

| 层 | 目录 | 职责 | 不负责 |
|---|---|---|---|
| WEB | `XBRL-WEB` | 门户 UI、比对前端、图表渲染服务 | 业务规则、持久化、监管报送逻辑 |
| FUNCAREA | `XBRL-FUNCAREA` | 报送、签章、Office 辅助、SOAP 契约、平滑迁移工具、依赖 Starter | XBRL 实例主模型与校验引擎主体 |
| BUSAREA | `XBRL-BUSAREA` | XBRL 核心、报告生成、校验、财务指标；Apollo 部署模板 | 纯前端；通用中台基础数据全集 |
| MIDAREA | `XBRL-MIDAREA` | 公共库、ETL、比对、Excel、传输工具、系统管理/基础数据、数据迁移 | 监管侧 SOAP 报送主流程（在 FUNCAREA） |

**DOCUMENT_FACT**：各层 `CLAUDE.md`；**CODE_FACT**：独立 Gradle/前端工程结构。

## 典型依赖方向

```text
WEB (浏览器/Node)
  → 调用 FUNC / BUS / MID 暴露的 HTTP/RPC（前端 views 线索，接口契约待按模块核）
FUNCAREA services
  → xbrl-dependency-starter、xbrl-common、部分 BUS/MID api（如 smooth-tool → xbrl-xbrl-api）
BUSAREA services
  → 本域 *-api、xbrl-common、跨域 *-api（xbrl-xbrl-service 依赖面最广）
MIDAREA
  → xbrl-common / xbrl-excel 等库；etl/systemmanagement 亦依赖 BUS api
```

**INFERENCE**：业务编排重心在 `xbrl-xbrl-service`；报告导出相对独立（`xbrl-report` 未依赖 `xbrl-xbrl-api`）。

## api / service / servlet 拆分

**DOCUMENT_FACT**（`XBRL-BUSAREA/CLAUDE.md`，FUNCAREA 报送/签章同类）：

| 子工程 | 产出 | 内容 |
|---|---|---|
| `*-api` | JAR | RPC 接口 + DTO；无业务逻辑 |
| `*-service` | 可运行 JAR | Controller / Service / DAO / Mapper |
| `*-servlet` | WAR | 包装 service，Tomcat 部署；`XbrlStarterApp` |

MID 中 **etl / systemmanagement** 遵循三件套；**common / excel** 为库；**compare / transfer / datamigration** 为单体或 service 单仓。

## 证据

- `XBRL-MIDAREA/CLAUDE.md`
- `XBRL-BUSAREA/CLAUDE.md`
- `XBRL-FUNCAREA/CLAUDE.md`
- 各模块 `build.gradle` / `settings.gradle`

## 待确认

- 生产以 JAR（`*Application`）还是 WAR（`XbrlStarterApp`）为主部署形态（按环境可能双轨）。
- 前端到后端的网关/RPC 路由表未在本仓统一文档化。
