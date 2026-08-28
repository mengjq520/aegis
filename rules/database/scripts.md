---
description: Oracle 脚本、MySQL 脚本、DDL 模板、建表模板、存储过程模板
alwaysApply: false
paths: **/*.sql
---

# 数据库编码约束 — 脚本模板

新建 DDL / 过程必须按下列模板。未写出的不作为闸门。

> **来源**: 恒生数据库编码规范.md

## Oracle DDL 模板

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

## MySQL DDL 模板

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

## 索引创建

```sql
CREATE INDEX idx_table_col ON t_table(col1, col2);
CREATE UNIQUE INDEX uk_table_col ON t_table(col1);
```

## 存储过程/函数头注释模板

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
