---
description: SQL标准、四库脚本、DDL/DML、多库方言、goldendb
alwaysApply: false
---

# SQL 标准规范

[LOAD-WHEN]
- 新建/修改表、字段、索引、DDL/DML
- 修改标准字段、标准数据字典或 Mapper SQL

[约束]
- 固定四库 `oracle`、`oboracle`、`gaussdbopengauss`、`dm` 脚本齐全且语义一致。
- GoldenDB 为条件第 5 套：对应模块 `deploy/sqls/goldendb/` 目录存在时生成（较新分支与 develop 有该目录，老分支没有），目录不存在则跳过。
- `mysql` 固定不生成（即使 `deploy/sqls/mysql/` 目录存在，也不为其生成脚本）。
- DM 使用 GBK，其余 UTF-8。
- 脚本只进入对应模块 deploy/sqls，禁止修改 isms6-system-database。
- 【强制】表结构变动（新增表、新增/修改字段、索引、约束）时，除新增对应版本的变更脚本外，必须同步回改该表的**历史全量建表脚本**（首次 `CREATE TABLE` 那份），使其结构与最新 version 一致；禁止只追加增量脚本而让历史建表脚本停留在旧结构。全量脚本同样按五库维护（DM GBK、其余 UTF-8），并与变更脚本在同一需求内一并提交。
- 【强制】代码中的 SQL 脚本**不添加表/列注释**（`COMMENT`、`COMMENT ON COLUMN`、MySQL `COMMENT '...'`），除非用户明确要求。
- DML 幂等；DDL 先判断对象，按现有项目风格创建约束和索引。
- SQL/MyBatis 禁止默认使用 MySQL 方言（如 limit 1）。
- DDL、标准字段和标准字典必须先核对 `../isms6-ares` 当前 diff 和元数据。
- 【强制】按表的所有权决定字段来源：
  - **我方定义的表**：新增或修改的字段必须能在 `../isms6-ares` 的 `元数据/metadata/stdfield.stdfield` 命中标准字段；未命中时先追加标准字段，并同步该表的 `*.table` 定义，与 DDL 在同一需求内一并提交。
  - **上游/客户定义的表**（表结构由客户给定、由客户直接写入）：以对方定义作为唯一真源，允许使用 ares 中不存在的字段；不要求回写 `*.table` 或 `stdfield.stdfield`。DDL 只需与上游定义逐列一致，设计方案与脚本注释须注明「本表由上游定义」及上游来源。
- 标准字典 DML 进入 pubmodu default 目录，目标表 TP_DATADICT，不得使用 tsys_dict_item。
- 各库脚本末尾不得包含 `exit;` 等客户端命令。
- 新增或修改 deploy SQL 后，必须在 verify 阶段通过 `z-db-script-verify --workflow-required`；执行必须绑定用户确认的 sql-plan，报告需对应当前 Change、Spec revision、plan_id 和文件 SHA-256。
- 五库对应文件不齐、任一目标库未启用、报告缺失/过期或执行失败时，不得宣称验证通过。

## 表列定义规范

- ISMS6 表列一律 `NOT NULL`，未填值用默认空格表示（`DEFAULT ' '`）；新增列禁止可空。
- Java 侧与 `NullValueHandler`（空串 `""` → `' '`）配套使用，保证空值写入满足 NOT NULL 约束。

## 决策与目录

- 基础表结构和初始化数据进入 `default`。
- 权限、组件等业务框架 SQL 进入 `bizframe`。
- 版本从 pom.xml 获取并去除 SNAPSHOT 后缀。
- 文件名：`{YYYYMMDD}_{DDL|DML}_{表名}_v{序号}.sql`。

## DML

写明功能，判断表和记录存在，保持幂等；提交策略按目标数据库和项目既有模式，不承诺跨 DDL 回滚。

## 兼容

需要第一条时优先项目分页/兼容工具；无合适工具可查列表后在 Java 侧取第一条。标识符、类型、默认值和匿名块必须按每种数据库现有脚本实现，禁止复制 Oracle 后只改目录。

## GoldenDB（goldendb）方言

GoldenDB 是 MySQL 兼容分布式数据库，仓库中为独立维护的第 5 套脚本（`deploy/sqls/goldendb/`）。方言写法以 goldendb 目录现存脚本为基准，禁止把 Oracle 方言照搬过来，但必须与 oracle/dm/oboracle/gaussdbopengauss 保持语义一致（仅方言不同）。goldendb 与 oracle 的 825 份对应文件中 823 份存在方言差异，以下按类别列出全部差异。

### 过程与结构

| 差异 | goldendb（MySQL 兼容） | oracle/dm/oboracle/gaussdbopengauss |
|------|------------------------|--------------------------------------|
| 过程封装 | `DELIMITER $$` + `CREATE PROCEDURE migrate_proc()` + `BEGIN…END$$` + `DELIMITER ;` + `CALL migrate_proc();` + `DROP PROCEDURE IF EXISTS migrate_proc;`（733 文件） | Oracle 匿名块：`declare v_cnt int; begin … end; /`（689 文件） |
| 变量声明 | `DECLARE v_cnt INT;` / `DECLARE v_rowcount INT;` | `v_cnt int;` / `v_rowcount number(10);` |
| 关键字大小写 | 大写：`INSERT INTO`/`SELECT`/`IF … THEN`/`END IF`/`COMMIT`/`DECLARE` | 小写：`insert into`/`if … then`/`end if`/`commit` |

### 对象存在性判断（两侧都有多种写法，需按场景对齐）

| 目标 | goldendb | oracle/dm/oboracle/gaussdbopengauss |
|------|----------|--------------------------------------|
| 表（标准） | `information_schema.tables WHERE table_schema='isms6_busi' AND table_name='xxx'`（644） | `all_tables WHERE owner=upper('isms6_busi') AND table_name=upper('xxx')`（467），或用 `user_tables WHERE user=upper('isms6_busi')`（53） |
| 对象/过程 | `information_schema.tables WHERE table_schema=DATABASE() AND table_name='xxx'` | `select count(*) from dual where exists(select * from user_objects where object_name=upper('xxx'))`（148） |
| 列 | `information_schema.columns`（36） | `user_tab_columns`/`all_tab_columns`（27/3） |
| schema 引用 | `'isms6_busi'` 或 `DATABASE()` | 恒 `upper('isms6_busi')` |
| 表名字面量 | `table_name='xxx'`（不包 upper） | `table_name=upper('xxx')` |

### DDL

| 差异 | goldendb | oracle/dm/oboracle/gaussdbopengauss |
|------|----------|--------------------------------------|
| 动态建表 | `SET @v_sql='…'; PREPARE stmt FROM @v_sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;`（13） | `v_sql := '…'; execute immediate v_sql;`（66） |
| 主键自增 | `BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY`（26） | `number(20,0) DEFAULT 0 NOT NULL` + `execute immediate 'ALTER TABLE … ADD CONSTRAINT … PRIMARY KEY'` + Oracle 序列 `create sequence` |
| 字符串类型 | `VARCHAR(n)`（52） | `varchar2(n)`（44） |
| 数值类型 | `BIGINT` / `DECIMAL(14,6)` | `number(20,0)` / `number(14,6)` |
| 时间戳默认值 | `DECIMAL(14,6) DEFAULT DATE_FORMAT(NOW(),'%Y%m%d.%H%i%s')` | `number(14,6) DEFAULT to_number(to_char(sysdate,'YYYYMMDD.HH24MISS'))` |
| 建表注释 | `--` 注释 | `prompt`（SQL*Plus 命令） |
| 序列 | 无（靠 AUTO_INCREMENT） | 主表常配套 `create sequence 表名_s` |

### 表达式

| 差异 | goldendb | oracle/dm/oboracle/gaussdbopengauss |
|------|----------|--------------------------------------|
| 字符串拼接 | `CONCAT('…', CHAR(13), CHAR(10), '…')`（41） | `'…'||chr(13)||chr(10)||'…'`（59） |

goldendb 存储过程模板：

```sql
DELIMITER $$
DROP PROCEDURE IF EXISTS migrate_proc$$
CREATE PROCEDURE migrate_proc()
BEGIN
    DECLARE v_cnt INT;
    SELECT COUNT(*) INTO v_cnt FROM information_schema.tables
    WHERE table_schema = 'isms6_busi' AND table_name = 'tp_datadict';
    IF v_cnt = 1 THEN
        -- 增量 DML
    END IF;
END$$
DELIMITER ;
CALL migrate_proc();
DROP PROCEDURE IF EXISTS migrate_proc;
commit;
```

[DISCLOSE-WHEN]

生成 DDL/DML、处理元数据或多库（含 goldendb）方言差异时，必须读取 `.claude/references/rules/sql-multidb-guide.md`。

[常见错误]
- 单库脚本、错误编码、非幂等。
- 把元数据和 SQL 脚本混为一谈。
- 未核对 ares diff。
- 使用 limit 1、错误字典表或客户端命令。
- goldendb 脚本误用 Oracle 方言（本项目已发生，见 `20260804_DML_TP_DATADICT_v06.sql`）：用 `all_tables`/`upper(owner)` 做表存在性判断（应 `information_schema.tables WHERE table_schema='isms6_busi'`）、用 `declare…begin…end;/` 匿名块（应 `DELIMITER $$`+`CREATE PROCEDURE`）、用 `execute immediate`/`varchar2`/`number`/`prompt`/`create sequence`/`||chr()`（应分别 `PREPARE…EXECUTE`/`VARCHAR`/`DECIMAL`/`--`/无序列/`CONCAT(…,CHAR())`）。
