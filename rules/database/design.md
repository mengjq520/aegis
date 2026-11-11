---
description: 数据库命名、表名、字段名、索引名、建表、主键、外键、约束
alwaysApply: false
paths: **/*.sql
---

# 数据库编码约束 — 设计

下列条款均为必须。未写出的习惯不作为闸门。

> **来源**: 恒生数据库编码规范.md

## 命名规范

- 【强制】禁止使用数据库关键字和保留字
- 【强制】新增字段先查 `isms6-ares` 的 `元数据/metadata/stdfield.stdfield` 是否已有同义标准字段（如 `fund_code`/`fund_name`），有则复用其名称与类型；禁止自造 `prod_code`/`prod_name` 这类同义字段。
- 【强制】上一条只约束我方定义的表。上游/客户定义并由其直接写入的表，以对方表结构为准，不要求字段存在于 stdfield，也不要求回写 `*.table`；判断口径见 `domain/sql-standards.md` 的表所有权条款。

## 设计规范

### 通用

- 【强制】禁止使用外键，外键约束在应用层处理

### MySQL 特有

- 【强制】所有表必须有主键

### Oracle 特有

- 【强制】字段添加注释 `COMMENT ON COLUMN`，字符字段明确 CHAR/VARCHAR2

## 格式规范

- 【强制】缩进 2 空格，禁止 Tab
- 【强制】一行一条语句
- 【强制】`begin`/`end` 独立成行
