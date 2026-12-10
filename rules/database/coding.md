---
paths:
  - "**/*.sql"
  - "**/mapper/**/*.xml"
  - "**/mapper/**/*.java"
  - "**/*Mapper.xml"
  - "**/*Mapper.java"
  - "**/repository/**/*.java"
  - "**/*Repository.java"
---

# 数据库编码约束

下列条款均为必须。未写出的习惯不作为闸门。

> **来源**: 恒生数据库编码规范.md

## 设计

### 命名规范

- 【强制】禁止使用数据库关键字和保留字

### 设计规范

- 【强制】禁止使用外键，外键约束在应用层处理
- 【强制】MySQL 所有表必须有主键
- 【强制】Oracle 字段添加注释 `COMMENT ON COLUMN`，字符字段明确 CHAR/VARCHAR2

### 格式规范

- 【强制】缩进 2 空格，禁止 Tab
- 【强制】一行一条语句
- 【强制】`begin`/`end` 独立成行

## SQL

### 变更核验（Aegis 执行约束）

- 【强制】语义、结构或性能相关的 SQL 变更，先定位目标版本 SQL、参数与调用关系；按影响范围核验业务口径（svn-query）及相关表、字段、类型、索引和数据库版本（见 `rules/common/table-design.md` 的结构证据约束）。纯格式调整不额外查询。涉及 Java/XML 时本节及下述 SQL 条款仅适用于其中的 SQL，不改写宿主语言格式。
- 【强制】检查参数绑定、空值、精度、关联基数、重复行、事务及目标数据库方言等与变更有关的风险。按影响验证结果、边界与回归；性能变更在已授权的测试环境核验执行计划与性能数据。不能实测时记录未验证项，不把静态判断当作实测结果。
- 【强制】Database MCP 仅使用已实际注册的只读元数据工具，不假定支持任意 SQL 或执行计划；不得借此执行 DDL、DML 或读取业务行数据。实际 SQL 验证使用授权测试环境，不因代码修改授权而直接变更生产数据库。

### DML 规范

- 【强制】SELECT 语句必须指定字段名，禁用 `SELECT *`
- 【强制】INSERT 必须指定字段名列表
- 【强制】UPDATE/DELETE 必须有 WHERE 条件（全量操作需注释说明）
- 【强制】禁止大事务操作

### WHERE 条件

- 【强制】禁止对索引列使用函数或运算（如 `WHERE TO_CHAR(date_col) = 'xxx'`），会导致索引失效
- 【强制】禁止 `WHERE` 条件中 `!=`、`<>`、`NOT IN` 对索引列使用（可能全表扫描）
- 【强制】`WHERE` 条件中禁止隐式类型转换（如字符串字段用数字比较）

### JOIN 规范

- 【强制】禁止超过 5 张表的 JOIN
- 【强制】禁止 LEFT JOIN 后侧使用 `IS NULL` 模拟 NOT IN（应改用 NOT EXISTS）

### 聚合与排序

- 【强制】`GROUP BY` 字段必须与 `SELECT` 非聚合字段一致
- 【强制】分页查询必须带 `ORDER BY`

### 函数与过程

- 【强制】禁止使用数据库特有函数，必须用通用标准 SQL 函数
- 【强制】存储过程必须捕获异常，并向调用者返回明确错误信息

### 注释

- 【强制】注释紧挨所描述代码（上方或右方），与代码同等缩进

## 脚本模板

新建 DDL / 过程必须按下列模板。

### Oracle DDL 模板

```sql
-- ============================================
-- 对象名称: t_cust_info
-- 中文名称: 客户信息表
-- 创建人:   xxx
-- 创建日期: yyyy-mm-dd
-- 功能说明: 存储客户基本信息
-- 修改记录:
--   yyyy-mm-dd xxx 修改xxx
-- ============================================
CREATE TABLE t_cust_info (
  id       NUMBER(20) NOT NULL,
  cust_no  VARCHAR2(32) NOT NULL,
  cust_name VARCHAR2(128),
  create_time DATE DEFAULT SYSDATE,
  CONSTRAINT pk_cust_info PRIMARY KEY (id)
);
COMMENT ON TABLE t_cust_info IS '客户信息表';
COMMENT ON COLUMN t_cust_info.id IS '主键ID';
COMMENT ON COLUMN t_cust_info.cust_no IS '客户编号';
COMMENT ON COLUMN t_cust_info.cust_name IS '客户名称';
```

### MySQL DDL 模板

```sql
-- ============================================
-- 对象名称: t_cust_info
-- 中文名称: 客户信息表
-- 创建人:   xxx
-- 创建日期: yyyy-mm-dd
-- 功能说明: 存储客户基本信息
-- 修改记录:
--   yyyy-mm-dd xxx 修改xxx
-- ============================================
CREATE TABLE `t_cust_info` (
  `id`         BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `cust_no`    VARCHAR(32) NOT NULL COMMENT '客户编号',
  `cust_name`  VARCHAR(128) DEFAULT NULL COMMENT '客户名称',
  `create_time` DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_cust_info_cust_no` (`cust_no`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='客户信息表';
```

### 索引创建

```sql
CREATE INDEX idx_table_col ON t_table(col1, col2);
CREATE UNIQUE INDEX uk_table_col ON t_table(col1);
```

### 存储过程/函数头注释模板

```sql
-- ============================================
-- 过程/函数名: p_xxx
-- 功能说明:   XXXX
-- 创建人:     xxx
-- 创建日期:   yyyy-mm-dd
-- 输入参数:   p_param1 IN VARCHAR2 -- 参数说明
-- 输出参数:   p_out1 OUT NUMBER -- 输出说明
-- 返回值:     0:成功 -1:失败
-- 修改记录:
--   yyyy-mm-dd xxx 修改xxx
-- ============================================
```
