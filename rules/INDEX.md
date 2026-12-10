# 规则加载索引

本文件随 Aegis 安装到业务仓库的 `.claude/rules/INDEX.md`，是规则选择说明，不替代专题规则正文。

## 加载原则

- Claude Code 原生发现本目录下的 Markdown 规则；专题规则通过 YAML Frontmatter 的 `paths` 声明适用文件范围，由 Claude Code 自动匹配和加载。
- 当前任务涉及的文件若已匹配对应 `paths`，不需要再由 Hook、脚本或 Agent 重复加载该规则。
- 仅对无法通过文件路径表达的语义触发规则，才按下表提示显式 Read 对应专题文件。未实际读取或未由 Claude Code 原生匹配加载，不得声称已加载。
- 只读取当前任务相关的专题规则；上下文压缩后若规则内容不再可用，重新 Read。
- 本仓库中的规则路径相对 `rules/`；安装时 `rules/` 目录整体复制为业务仓库的 `.claude/rules/`。
- 建表或修改表结构时，同时 Read `database/coding.md` 与 `common/table-design.md`。

## 领域规则

- 领域规则源文件放在本仓库 `rules/domain/<模块目录名>.md`，安装后位于业务仓库 `.claude/rules/domain/<模块目录名>.md`。
- 每份领域规则必须使用 Claude Code 原生 YAML `paths` 前置元数据限定适用文件；不得创建无 `paths` 的领域规则，以免其在每次会话启动时加载。
- 文件路径匹配时由 Claude Code 自动加载；仅用户提及模块名而没有打开匹配文件时，才按需 Read 对应领域规则。
- 未匹配的领域规则不加载、不引用。明确需要的领域规则不存在时标记为未知，不得自行补写或猜测。

## 语义触发索引

| 命中 | 按需 Read |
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
