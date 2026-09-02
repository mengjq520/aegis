# 规则加载

路径相对本目录（业务仓即 `.claude/rules/`）。禁止改本表登记 domain。禁止把本表写入 `AGENTS.md` / `CLAUDE.md`。

- INDEX：命中下表关键词 → Read 对应文件。未 Read = 未加载。压缩后须再 Read。Hook 回注本文件 ≠ 已加载专题。禁止凭记忆。
- domain：SessionStart 只给文件名/别名。当前路径或用户话命中 `<stem>` 或别名 → Read `domain/<stem>.md`（`.claude/rules/domain/` 优先于仓根 `rules/domain/`）。未匹配不引用。未 Read = 未加载。文件不存在标未知并停。禁止补本表。写新文件只写 `rules/domain/<模块目录名>.md`，只写【强制】。

## 命中表

| 命中                                         | 加载                        |
| -------------------------------------------- | --------------------------- |
| Git 提交、分支、commit                       | `common/git-convention.md`  |
| 知识图谱、graphify、建图、发布图谱           | `common/graphify.md`        |
| 经验 wiki、WikiSkill、失败模式、技能影响账本 | `common/wiki.md`            |
| MCP、`.mcp.json`、任务单字段                 | `common/api.md`             |
| 框架 md/yml/sh/py/json 资产写法              | `common/code-style.md`      |
| Java 源码、命名、异常、集合、线程            | `language/coding.md`        |
| 日志、SLF4J、LOG4J2                          | `common/logging.md`         |
| Vue 组件、props、template                    | `frontend/vue.md`           |
| JavaScript、ES6                              | `frontend/javascript.md`    |
| CSS、样式、class 命名                        | `frontend/css.md`           |
| HTML、template 标签                          | `frontend/html-template.md` |
| 前端性能、首屏、webpack                      | `frontend/performance.md`   |
| SQL、SELECT、DML                             | `database/sql.md`           |
| 建表、索引、字段命名                         | `database/design.md`        |
| Oracle/MySQL 脚本模板                        | `database/scripts.md`       |
| Redis、缓存、Jedis                           | `middleware/redis.md`       |
| RabbitMQ、消息队列                           | `middleware/rabbitmq.md`    |
| ZooKeeper、znode、Curator                    | `middleware/zookeeper.md`   |
