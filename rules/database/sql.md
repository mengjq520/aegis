---
description: SQL、查询、DML、SELECT、INSERT、UPDATE、DELETE、存储过程
alwaysApply: false
paths: **/*.sql
---

# 数据库编码约束 — SQL

下列条款均为必须。未写出的习惯不作为闸门。

> **来源**: 恒生数据库编码规范.md

## DML 规范

- 【强制】SELECT 语句必须指定字段名，禁用 `SELECT *`
- 【强制】INSERT 必须指定字段名列表
- 【强制】UPDATE/DELETE 必须有 WHERE 条件（全量操作需注释说明）
- 【强制】禁止大事务操作

## WHERE 条件

- 【强制】禁止对索引列使用函数或运算（如 `WHERE TO_CHAR(date_col) = 'xxx'`），会导致索引失效
- 【强制】禁止 `WHERE` 条件中 `!=`、`<>`、`NOT IN` 对索引列使用（可能全表扫描）
- 【强制】`WHERE` 条件中禁止隐式类型转换（如字符串字段用数字比较）

## JOIN 规范

- 【强制】禁止超过 5 张表的 JOIN
- 【强制】禁止 LEFT JOIN 后侧使用 `IS NULL` 模拟 NOT IN（应直接用 NOT IN/NOT EXISTS）

## 聚合与排序

- 【强制】`GROUP BY` 字段必须与 `SELECT` 非聚合字段一致
- 【强制】分页查询必须带 `ORDER BY`

## 函数与过程

- 【强制】禁止使用数据库特有函数，必须用通用标准 SQL 函数
- 【强制】存储过程必须捕获异常，并向调用者返回明确错误信息

## 注释

- 【强制】注释紧挨所描述代码（上方或右方），与代码同等缩进
