---
description: xbrl-dependency-starter、依赖收敛、starter
alwaysApply: false
---

# xbrl-dependency-starter

未写出的不是闸门。

- 【强制】禁止在本模块落业务功能代码。
- 【强制】仅当多个业务模块需要统一依赖版本、日志、中间件或数据库驱动时，才优先改本模块。
- 【强制】涉及 tomcat、kafka、bouncycastle、日志、数据库驱动等共性依赖时，必须先评估是否在本模块集中收敛，再决定是否在业务模块覆盖。
