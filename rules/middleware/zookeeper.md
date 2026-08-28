---
description: ZooKeeper、znode、节点、监听、选举、配置中心、注册中心、Curator
alwaysApply: false
paths: **/*Zk*.java, **/*Zookeeper*.java, **/*Curator*.java
---

# 中间件约束 — ZooKeeper

下列条款均为必须。未写出的习惯不作为闸门。

> **来源**: 中间件Zookeeper开发规范.md

## 命名规范

- 【强制】znode 用斜杠（/）分隔，必须以 `/[产品简称]` 为前缀

## ZooKeeper 对象

- 【强制】程序退出时优雅关闭 ZK 对象（Spring destroy 或 ShutdownHook）

## Curator 对象

- 【强制】退出时优雅关闭 Curator 对象
- 【强制】Curator 4.2.0+高版本 ZK 客户端连 3.4.x 服务端须指定低版本兼容模式

## 注册中心

- 【强制】直接使用 JRES 框架，不自定义注册框架

## 数据协调

- 【强制】禁止用 UUID 等随机值建永久节点

## 集群选主

- 【强制】用临时节点锁时监听 Disconnected 事件，以临时节点 session ID（非当前会话）判断

## 序列号生成

- 【强制】ZK 服务端 ≥3.4.14（低版本有数据回滚 bug）
- 【强制】用临时序号节点（永久节点浪费资源+造成跳号）
- 【强制】序列号父节点下禁建非序号子节点（会造成跳号和 NodeExists 异常）
