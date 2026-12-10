# Rules 加载索引

本文件是 Aegis 项目的 Rules 选择入口，位于 Claude Code 原生项目规则目录 `.claude/rules/`。本文件不替代专题规则正文，也不触发 Skill 或 Workflow。

## 加载原则

- Claude Code 原生发现并加载本目录中的 Markdown 规则；带有 `paths` 前置元数据的规则，仅在目标文件路径匹配时自动加载。
- 当前任务命中下表关键词时，仍须显式 Read 对应专题规则正文；只有实际读取或由 Claude Code 按路径自动加载后，才视为已加载。不得凭记忆引用规则。
- 只加载当前任务、目标文件及涉及技术相关的规则，不全量读取目录。任务范围变化或上下文压缩导致规则内容丢失时，重新读取相关规则。
- 规则文件中的路径均相对本目录；新增规则放在对应专题子目录。
- 建表或修改表结构时，同时 Read `database/coding.md` 与 `common/table-design.md`。
- 规则文件不可读或不存在时，说明缺失项；仅当缺失影响必要约束或验收时，阻塞对应操作。

## 领域规则

- 领域规则仅从当前项目的 `.claude/rules/domain/` 按需发现，不回退到仓根 `rules/domain/` 或其他项目目录。
- 每份领域规则必须声明 Claude Code 原生 `paths` 前置元数据，将其限定到对应业务代码或文档路径；禁止创建不带 `paths` 的领域规则，否则该规则会在每次会话启动时加载。
- 当前任务涉及的文件路径匹配领域规则的 `paths` 时，由 Claude Code 原生加载；仅用户提及模块名或别名但未打开匹配文件时，按需 Read 对应 `domain/<模块名>.md`。
- 未匹配的领域规则不加载、不引用；明确需要的领域规则不存在时标记为未知，仅阻塞依赖该规则的操作。
- 禁止将领域规则登记到本索引；新增领域规则只写入 `.claude/rules/domain/<模块目录名>.md`，只写【强制】约束。

## 命中表

| 命中 | 加载 |
|---|---|
| 知识图谱、Graphify、建图、发布图谱 | `common/graphify.md` |
| 经验 Wiki、WikiSkill、失败模式、技能影响账本 | `common/wiki.md` |
| MCP、`.mcp.json`、任务单字段 | `common/api.md` |
| 框架 Markdown/YAML/Shell/Python/JSON 资产写法 | `common/code-style.md` |
| Java 源码、命名、异常、集合、线程 | `language/coding.md` |
| 日志、SLF4J、Log4j2、DLOG、C++ 日志 | `common/logging.md` |
| Vue、JavaScript、CSS、HTML、template | `frontend/coding.md` |
| 前端性能、首屏、webpack | `frontend/performance.md` |
| SQL、建表、索引、脚本模板 | `database/coding.md` |
| 表结构设计、DDL 变更、字段变更、实体与表映射 | `common/table-design.md` |
| Redis、缓存、Jedis | `middleware/redis.md` |
| RabbitMQ、消息队列 | `middleware/rabbitmq.md` |
| ZooKeeper、znode、Curator | `middleware/zookeeper.md` |
