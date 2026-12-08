---
description: Redis、缓存、键命名、过期、分布式锁、pipeline、Lua、Jedis
alwaysApply: false
paths: **/*Redis*.java, **/*Jedis*.java, **/redis/**
---

# 中间件约束 — Redis

下列条款均为必须。未写出的习惯不作为闸门。

> **来源**: 中间件Redis开发规范.md

## 命名规范

- 【强制】Key 用冒号（:）分隔，必须以 `[产品简称]:` 为前缀
- 【强制】Key 不含特殊字符（空格、换行、引号、转义字符）
- 【强制】Key ≤255 字节

## 键值使用

- 【强制】Key 必须设过期时间：过期打散防集中；冷数据占用致热数据淘汰
- 【强制】禁止在公用 Redis 用大 Key：
  - Key ≤250 字节
  - String value ≤10KB
  - 集合元素 ≤5000 个，单元素 ≤10KB
  - 大字段场景单独集群部署

## 命令规范

- 【强制】禁用 `rename`、`keys`、`flushall`、`flushdb`。用 `scan` 替代 `keys`
- 【强制】禁止 `sort`、`sinter`、`sinterstore`、`zunionstore`、`zinterstore`
- 【强制】`scan` 必须带匹配模式；禁止无模式全库扫描
