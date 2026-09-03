---
description: 项目结构识别、模块边界、落点、架构、主调用链
alwaysApply: false
---

# 项目结构识别指南

[LOAD-WHEN]
- 第一次进入仓库
- 需要定位代码落点
- 需要判断模块边界、子模块职责、目录归属

[约束]
- 修改已有方法前，先了解完整调用链，识别各节点职责边界，新增代码遵循原职责边界
- 先识别模块边界，再生成代码。不区分 *-api 和 *-server 子模块直接落代码
- 优先沿用现有主调用链（统一网关 → @CloudService → @CloudComponent → Manage → Mapper → Entity），不把其他项目的默认架构直接套进来
- 公共能力归属 pubmodu，禁止塞进错误模块

[常见错误]
- 忽略统一网关，误加 Controller
- 不区分 *-api 和 *-server 子模块直接落代码
- 混淆模块职责，把公共能力塞进错误模块

---

## 项目概览

ISMS6.5 核心业务后端 — 投资合规监控平台。

技术栈：Java 8 / Spring Boot 2.6 / Hundsun JresCloud / Maven / MyBatis-Plus

主目录结构：

```text
isms6-system/
├── isms6-system-apps/       # 业务模块
├── isms6-system-booter/     # 统一启动层
├── isms6-system-support/    # 公共支持层
└── isms6-system-database/   # 数据库层
```

## 业务模块

| 模块 | 职责 |
|------|------|
| fundmodu | 产品/基金 |
| montmodu | 监控/合规 |
| infomodu | 信息管理 |
| pubmodu | 公共/配置/工具 |
| repmodu | 报表 |
| etlmodu | ETL |
| oldsystemmodu | 旧系统 |

## 模块分层

*-api: RPC接口/DTO | *-server: 实现/Entity/Mapper/Manage/SQL | *-dal: 数据访问

## 模块边界

每个业务模块通常采用以下结构：

```text
module-name/
├── module-name-api/      # RPC 接口、DTO、请求响应模型
└── module-name-server/   # 实现、业务逻辑、静态资源、SQL 脚本
```

判断落点时遵循：
- 对外暴露接口、DTO、请求响应模型 -> *-api
- 业务实现、Manage、Mapper、Entity、静态页面、部署脚本 -> *-server

## 主调用链

```text
统一网关 -> @CloudService -> @CloudComponent -> Manage -> Mapper -> Entity
```

使用原则：
- 普通业务功能：优先 @CloudService + @CloudComponent
- 特殊 HTTP 能力：文件上传下载、第三方直连 HTTP、特定 Web 页面
- 页面/菜单能力与权限脚本强相关时，需要同步应用 permission-script.md

## 与其它 rule 的关系

- 需要生成代码细节 -> 读取 code-standards.md
- 需要菜单或接口权限脚本 -> 读取 permission-script.md
- 需要 SQL 脚本 -> 读取 sql-standards.md
- 需要序列 -> 读取 sequence.md
