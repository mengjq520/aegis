# 规则加载

所有会加载本文件的 AI 编程客户端共用本索引。入口只引用本文件，禁止把本表复制进 `AGENTS.md` / `CLAUDE.md`。

路径相对本目录（业务仓即 `.claude/rules/`）。

## 加载

- 改文件或执行对应操作前，生效的专题规则仅限本表命中且本会话已 Read 的文件。未命中或未 Read 的禁止当作已加载，不得改、不得提交。
- 本表是唯一目录。任何客户端对规则文件的自动附加都不是第二套索引；未自动附加的仍须按本表 Read。
- 会话压缩后须再按本表 Read 命中文件。Hook 回注本索引不等于已加载专题规则。

命中后必须 Read 对应文件再执行，禁止凭记忆。

| 命中                               | 加载                        |
| ---------------------------------- | --------------------------- |
| Git 提交、分支、commit             | `common/git-convention.md`  |
| 知识图谱、graphify、建图、发布图谱 | `common/graphify.md`        |
| MCP、`.mcp.json`、任务单字段       | `common/api.md`             |
| 框架 md/yml/sh/py/json 资产写法    | `common/code-style.md`      |
| Java 源码、命名、异常、集合、线程  | `language/coding.md`        |
| 日志、SLF4J、LOG4J2                | `common/logging.md`         |
| Vue 组件、props、template          | `frontend/vue.md`           |
| JavaScript、ES6                    | `frontend/javascript.md`    |
| CSS、样式、class 命名              | `frontend/css.md`           |
| HTML、template 标签                | `frontend/html-template.md` |
| 前端性能、首屏、webpack            | `frontend/performance.md`   |
| SQL、SELECT、DML                   | `database/sql.md`           |
| 建表、索引、字段命名               | `database/design.md`        |
| Oracle/MySQL 脚本模板              | `database/scripts.md`       |
| Redis、缓存、Jedis                 | `middleware/redis.md`       |
| RabbitMQ、消息队列                 | `middleware/rabbitmq.md`    |
| ZooKeeper、znode、Curator          | `middleware/zookeeper.md`   |

## 扩展

本目录由 Aegis 维护。业务仓禁止修改 `.claude/rules/`。硬约束只以 `AEGIS.md` 为准。
本目录 `domain/_template.md` 只供复制，禁止列入任何 INDEX 命中表。

业务规则只写在业务仓根目录 `rules/domain/`。业务根 `AGENTS.md` 必须同时引用 `.claude/AEGIS.md`、`.claude/rules/INDEX.md`、业务根 `rules/INDEX.md`。本表不列具体业务文件；命中行只写在业务 `rules/INDEX.md`，路径相对业务 `rules/`。禁止另建 `MODULE-INDEX.md` 或第二套目录。

命中列必须能打中改代码时的路径或用户口径（模块目录名 + 别名）。一条规则对应一个可判定对错的文件，禁止把整摊业务写进同一个 md。未写出的习惯不作为闸门。条款写【强制】可观察行为；禁止把 Controller/方法清单当规则。

多模块产品优先按 Gradle/Maven 模块各一文件，文件名与模块目录同名（如 `domain/xbrl-sign.md`），不要 `module-` 前缀。仅当同一口径跨两个模块都必须守时，再拆主题文件。

| 命中                           | 加载                     |
| ------------------------------ | ------------------------ |
| 模块目录名、该模块业务别名     | `domain/<模块目录名>.md` |
| 跨模块口径（仅当两模块都要守） | `domain/<口径主题>.md`   |
