---
description: 序列配置、主键策略、全局序列、IDGenerator、组合表
alwaysApply: false
---

# 序列配置规范

[LOAD-WHEN]
- 新建表
- 设计主键策略
- 遇到主表 + _modify 组合表
- 需要配置 IDGenerator.json

[约束]
- 单表使用普通序列，Entity 使用 @GlobalSequence(value = "表名_s")，保留 @KeySequence("mybatisGenerator")，DDL 末尾创建序列
- 主表 + _modify 组合表必须使用全局序列，同步配置 IDGenerator.json 和 TGlobalSequence DML
- 组合表：主表 @GlobalSequence(value = "主表名", type = GlobalSequence.GLOBAL)，_modify 表 @GlobalSequence(value = "主表名", isModify = true, type = GlobalSequence.GLOBAL)
- IDGenerator.json 中主表和 _modify 表的 key 必须相同，sequence_name 格式为 isms6:sequence:主表名
- 必须生成 oracle、dm、oboracle、gaussdbopengauss 四套数据库 DML 脚本

[常见错误]
- 把 _modify 表当普通序列处理
- @GlobalSequence 注解参数不一致
- 忘记补 TGlobalSequence DML

---

## 决策

- 单表 -> 普通序列
- 主表 + _modify -> 全局序列

## 模式一：普通序列

适用场景：单表，使用数据库自增序列。

核心规则：
- Entity 使用 @GlobalSequence(value = "表名_s")
- 保留 @KeySequence("mybatisGenerator")
- DDL 脚本末尾创建 表名_s
- 不需要配置 IDGenerator.json

## 模式二：全局序列

适用场景：主表 + 主表 _modify 组合表。

核心规则：
- 主表：@GlobalSequence(value = "主表名", type = GlobalSequence.GLOBAL)
- _modify 表：@GlobalSequence(value = "主表名", isModify = true, type = GlobalSequence.GLOBAL)
- IDGenerator.json 中主表和 _modify 表必须映射到相同 key
- 需要通过 DML 脚本插入 TGlobalSequence

## IDGenerator.json 规则

全局序列模式下：
- name 使用表名
- 主表和 _modify 表的 key 必须相同
- sequence_name 格式为 isms6:sequence:主表名

## TGlobalSequence DML 规则

- 需要生成 oracle、dm、oboracle、gaussdbopengauss
- dm 使用 GBK 编码
- 其他使用 UTF-8 编码
- 当前值需要结合主表与 _modify 表现有最大值初始化

## 实施顺序

1. 先判断是否为组合表
2. 选择普通序列或全局序列
3. 配置 Entity 注解
4. 若为全局序列，再配置 IDGenerator.json
5. 生成对应数据库脚本
