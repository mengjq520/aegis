---
description: RabbitMQ、消息队列、交换机、exchange、queue、routing key、死信队列
alwaysApply: false
paths: **/*Rabbit*.java, **/*Amqp*.java, **/*MQ*.java
---

# 中间件约束 — RabbitMQ

下列条款均为必须。未写出的习惯不作为闸门。

> **来源**: 中间件Rabbitmq开发规范.md

## 命名规范

- 【强制】Vhost: 下划线（_）分隔，含产品简称
- 【强制】Exchange: 点（.）分隔，以 `exchange.[产品简称]` 为前缀
- 【强制】Topic(Routing Key): 点（.）分隔，含产品简称，不含特殊字符
- 【强制】Queue: 与 Topic 同规范，以 `queue.[产品简称]` 为前缀

## 使用限制

- 【强制】消息体 ≤4M（超过 4.5MB 服务异常）
- 【强制】集群部署用镜像模式，保证高可用
- 【强制】非双机房 `hs.mq.binder.[name].locateMaster` 设为 `false`
- 【强制】消息体不能为空
- 【强制】队列由消费端创建，禁止生产端创建队列
- 【强制】消息不保证不重复，消费端须做幂等处理
- 【强制】收发不得共用一个 binder
