# 规则加载

本索引是 Rules 层的按需加载入口。遵循用户指令及项目已有规则，不改变 Skill 的索引和调用方式。

- 规则根目录：优先查找当前业务项目的 `.claude/rules/`；框架通用规则使用实际安装的 Aegis `rules/`，源码仓开发时使用仓根 `rules/`。不跨无关项目查找，不硬编码绝对路径。
- INDEX：根据当前任务、目标文件及涉及技术匹配下表，实际 Read 对应规则文件后才视为已加载。同一相对路径优先采用项目规则，项目未提供时使用当前 Aegis 通用规则；不全量读取规则目录。未命中则不额外加载；任务范围变化或上下文压缩导致规则内容丢失时，重新读取相关规则。
- domain：按当前项目的 `.claude/rules/domain/`、仓根 `rules/domain/` 顺序，按需发现规则文件名及已声明的别名。当前路径或用户话命中模块名或别名时，Read 对应规则；不依赖 SessionStart 或 Hook 回注。未匹配不引用；已明确要求的领域规则缺失时标记未知，仅阻塞依赖该规则的操作。禁止在本表登记 domain；新增领域规则只写 `rules/domain/<模块目录名>.md`，只写【强制】。
- 对已匹配的通用规则，若实际文件不存在或不可读，说明缺失项，不假装已加载；仅当缺失影响必要约束或验收时阻塞对应操作。
- 建表同时加载 `database/coding.md` 与 `common/table-design.md`。
- 禁止把本表复制到 `AGENTS.md` / `CLAUDE.md`。索引不替代规则正文，不自动触发 Skill 或工作流。

## 命中表

| 命中                                         | 加载                       |
| -------------------------------------------- | -------------------------- |
| 知识图谱、graphify、建图、发布图谱           | `common/graphify.md`       |
| 经验 wiki、WikiSkill、失败模式、技能影响账本 | `common/wiki.md`           |
| MCP、`.mcp.json`、任务单字段                 | `common/api.md`            |
| 框架 md/yml/sh/py/json 资产写法              | `common/code-style.md`     |
| Java 源码、命名、异常、集合、线程            | `language/coding.md`       |
| 日志、SLF4J、LOG4J2、DLOG、C++ 日志          | `common/logging.md`        |
| Vue、JavaScript、CSS、HTML、template         | `frontend/coding.md`       |
| 前端性能、首屏、webpack                      | `frontend/performance.md`  |
| SQL、建表、索引、脚本模板                    | `database/coding.md`       |
| 表结构设计、表设计、DDL 变更、表字段变更、实体与表映射 | `common/table-design.md`   |
| Redis、缓存、Jedis                           | `middleware/redis.md`      |
| RabbitMQ、消息队列                           | `middleware/rabbitmq.md`   |
| ZooKeeper、znode、Curator                    | `middleware/zookeeper.md`  |
