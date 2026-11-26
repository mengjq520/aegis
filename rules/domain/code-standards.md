---
description: 代码生成标准、分层职责、RPC接口、Request/Response、Excel导入导出
alwaysApply: false
---

# 代码生成标准

[LOAD-WHEN]
- 开发或修改 Java 功能代码
- 新增或修改 RPC / HTTP 接口
- 新增或修改页面入口

[约束]
- 普通业务优先 `@CloudService + @CloudComponent`，不默认新增 Controller。
- 接口变更必须同步遵循 `permission-script.md`。
- Request 使用 Req 后缀、继承 QueryParam，并使用 `@EqualsAndHashCode(callSuper = true)`。
- Response 不包含 success/errorMsg，由 `RpcResultDTO` 统一包装。
- Service 返回 `RpcResultDTO<T>`，ServiceImpl 使用 `ResponseUtils.success()`。
- Service 只做 RPC 包装和转换，复杂业务下沉 Manage。
- 跨模块调用优先经当前模块 moduleApi，不默认直接 `@CloudReference` 其他模块 Service。
- 对外报文契约与落库列解耦：落库列改名（如 `PROD_CODE`→`FUND_CODE`）不得顺带改对外 JSON 字段名或接口文档，除非需求明确要求并同步接口文档版本。
- Excel 导入接收前端解析后的对象列表，后端不解析 Excel 文件。
- 前端业务错误使用 `IsmsBizExceptions.error(...)`。
- DTO、Req、Response、Entity 的非显而易见字段必须补业务说明。

通用编码规则见 `coding-style.md`，安全红线见 `security.md`。

## 分层职责

- **Entity**：数据库映射和字段元数据，实现 Serializable，不放业务编排；String 字段按项目模式配置 `@TableField(... NullValueHandler.class, jdbcType = JdbcType.VARCHAR)`。
- **Mapper**：继承 `BaseMapper<T>`，参数化持久层访问；自定义 SQL 写在 XML，不承载跨服务流程。
- **Manage/Manager**：单表领域逻辑、复杂查询、事务、批量查询和复用能力，可注入其他 Manage/Mapper，不直接对外暴露。
- **Help/Helper**：跨多表/多实体协调；单表 CRUD 不默认使用，不替代 Manage。
- **ServiceImpl**：`@CloudComponent` 实现 API，只做 RPC 暴露、参数/结果转换和统一包装，禁止直接注入 Mapper。
- **API**：`@CloudService` 定义跨模块稳定协议和 DTO，不泄漏 server 内部类型。

新增代码必须沿用当前调用链：统一网关 → `@CloudService` → `@CloudComponent` → Manage → Mapper → Entity。

## 接口与 Controller

- RPC/HTTP 接口和菜单入口同时命中权限资产规则。
- 已有统一网关时禁止为普通业务默认增加 Controller。
- 确需 Controller 时复用项目响应、异常、权限和日志体系，不能建立平行协议。
- Controller 仅用于文件上传下载、第三方直接 HTTP 调用或特定页面/静态资源入口；HTTP 下载返回 `ResponseEntity<Resource>`，不直接操作响应流。

## Request / Response

- Request 命名、继承关系、分页和字段语义与现有 API 保持一致。
- Response 只表达业务数据，不重复传输框架成功/失败字段。
- ServiceImpl 不手工构造 success/errorMsg，统一使用框架工具。

## 注入、异常与跨模块调用

- 优先构造器或项目现有一致的注入方式，禁止隐藏可变全局状态。
- 使用 `IsmsBizExceptions` 时引入项目标准包；`BaseBizException.getErrorCode()` 为 String，桥接到 Integer 类型错误码时显式 `Integer.valueOf(...)`。
- 跨模块能力优先封装到当前模块 moduleApi，隔离第三方 DTO 和 RPC 细节。

## 字段说明

缩写、枚举/状态、金额/数量/比例/时间、外部系统、兼容和控制开关字段必须说明业务含义、单位、取值和边界。

## 历史重构

- 迁移旧接口时先核对完整行为、权限、错误语义、导入/导出、批量回填和兼容字段。
- 不得因“沿用历史实现”跳过缺陷检查，也不得在未批准时顺手重构无关代码。

## Excel 导入

前端解析文件，后端接收 `List<LinkedHashMap<String,String>>` 或明确 DTO 列表；无逐行结果时可返回 `RpcResultDTO<Void>`。

## Excel 导出核心门禁

- 新增导出使用 `AbstractStreamExportService`，不新增 `@ExcelExport` 旧模式。
- `S/R/D` 泛型必须保持具体类型，禁止丢失运行时泛型的中间父类。
- 勾选和条件导出使用同一转换、字典和最大行数语义。
- 跨步骤缓存优先使用框架提供的 executionContext；仅在该框架明确以 ThreadLocal 实现且由 execute/finally 统一清理时使用，不自行新增通用 ThreadLocal 状态。
- ServiceImpl 通过 `StreamExportRegistry + ExportKey` 委托，不直接承载导出流程。

[DISCLOSE-WHEN]

涉及 `AbstractStreamExportService`、`StreamExportRegistry`、`ExportKey`、导出迁移、勾选/条件导出或导出上限时，必须读取 `.claude/references/rules/stream-export.md`。

[常见错误]
- 有统一网关仍新增 Controller。
- Service 写复杂业务或循环逐条查库/RPC。
- Request/Response 违反框架契约。
- 迁移导出时遗漏勾选分支、字典、关联回填、上限或旧注解清理。
