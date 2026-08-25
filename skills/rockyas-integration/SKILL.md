---
name: rockyas-integration
type: skill
description: 为 XBRL 新模块集成 Rockyas（Ras）Web 中间件。完成五项变更：build.gradle 补充依赖、RockyasConfig、application.properties、deploy 模板、afterinstall.sh。触发：新增模块需要 Rockyas 支持、模块补全 Web 容器兼容、Rockyas 集成。
version: 1.0.0
status: stable
responsibility: 为指定 XBRL 部署模块补齐 Rockyas Web 容器集成变更
targets: [claude]
tier: extension
risk: medium
triggers:
  - Rockyas 集成
  - rockyas
  - Ras Web 中间件
inputs:
  - name: module
    required: true
    description: 目标部署模块名或目录
outputs:
  - name: integration_summary
    format: markdown
    description: 已修改文件与验证要点
boundaries:
  - 仅适用于约定白名单内的部署模块
  - 不擅自扩展到非白名单模块
failure_codes:
  - code: MODULE_UNSUPPORTED
    meaning: 模块不在 Rockyas 支持白名单
gates:
  - user-confirm
tags: [xbrl, rockyas]
updated: 2026-08-13
---

# Rockyas 集成

为新模块添加 Rockyas（Ras）嵌入式 Web 服务器支持，作为 Tomcat/TongWeb/BES 之外的第四种 Web 容器选项。

## 适用范围

**仅以下部署模块支持 Rockyas 功能，其他模块（如 compare、datamigration、transfer 等）不需要集成。**

| 部署模块                      | 对应目录                |
| ----------------------------- | ----------------------- |
| hos-sva-xbrl                  | `xbrl-xbrl`             |
| hos-sva-xbrl-validateservice  | `xbrl-validate`         |
| hos-sva-xbrl-financeindex     | `xbrl-financeindex`     |
| hos-sva-xbrl-etl              | `xbrl-etl`              |
| hos-sva-xbrl-reportservice    | `xbrl-report`           |
| hos-sva-xbrl-reportsubmission | `xbrl-reportsubmission` |
| hos-sva-xbrl-systemmanagement | `xbrl-systemmanagement` |

## 集成五件套

每个模块必须完成五项变更：

| #   | 变更                   | 说明                                                                                      |
| --- | ---------------------- | ----------------------------------------------------------------------------------------- |
| 1   | build.gradle 依赖      | 9 个 Rockyas jar（2 个 starter + 7 个 embed）                                             |
| 2   | RockyasConfig.java     | `@Bean` 显式创建 `RasServletWebServerFactory` + `jarsToSkip`                              |
| 3   | application.properties | `spring.autoconfigure.exclude` 排除 Rockyas 自动配置                                      |
| 4   | deploy 模板            | autoconfigure 排除块 + rockyas Velocity 分支                                              |
| 5   | afterinstall.sh        | rockyas 分支：base64 解码写 ras.xml + 移除其他容器 jar；非 rockyas 分支调用 removeRockyas |

## 执行步骤

### Step 1：补充 build.gradle 依赖

在模块 `build.gradle` 的 `dependencies` 块插入 Rockyas 依赖。详见 [references/rockyas-deps.md](references/rockyas-deps.md)。

依赖范围选择：

- 模块已有 TongWeb/BES 用 `api` → 用 `api`
- 模块约定用 `implementation` → 用 `implementation`
- **遵循现有风格，各模块可不一致**

### Step 2：创建 RockyasConfig.java

创建条件配置类，通过 `@Bean` 显式创建 `RasServletWebServerFactory`，同时设置 `jarsToSkip` 跳过 JAR 扫描加速启动。

> **为什么用 @Bean 而非依赖自动配置**：Rockyas 和 Spring Boot 的 `ServletWebServerFactoryAutoConfiguration` 都是 `@AutoConfigureOrder(Integer.MIN_VALUE)`，处理顺序不确定。当 Tomcat 先处理时，Rockyas 的 `@ConditionalOnMissingBean(ServletWebServerFactory.class)` 永不满足。`@Bean` 显式创建可绕过此排序问题。

详见 [references/rockyas-config-java.md](references/rockyas-config-java.md)。

文件位置：`{module}/src/main/java/{package}/config/RockyasConfig.java`

### Step 3：排除 Rockyas 自动配置

在 `src/main/resources/application.properties` 新增：

```properties
spring.autoconfigure.exclude=com.rockyas.boot.autoconfigure.web.servlet.ServletWebServerFactoryAutoConfiguration
```

本地开发默认用 Tomcat，排除 Rockyas 自动配置避免冲突。

### Step 4：补充 deploy 模板

两处插入：autoconfigure 排除块（`#if != rockyas`）和 rockyas license 分支（`#elseif == rockyas`）。详见 [references/rockyas-deploy-template.md](references/rockyas-deploy-template.md)。

**仅当模块有独立 deploy 模板时执行此步骤。**

### Step 5：补充 afterinstall.sh

在 `servlet/template/afterinstall.sh` 的 webtype 条件块内插入 rockyas 分支。详见 [references/rockyas-afterinstall.md](references/rockyas-afterinstall.md)。

**仅当模块有独立 servlet deploy 模板时执行此步骤。**

### Step 6：验证

```bash
cd {module} && gradle build -x test
```

BUILD SUCCESSFUL 即通过。

## 不需要变更的文件

以下文件**不要修改**：

- `deploy/deploy.xml` — 不需要添加 Rockyas 标签
- `servlet.gradle` — 不需要添加 `QIN1.0-Rockyas` label

## 已集成模块参考

| 模块                  | build.gradle               | RockyasConfig.java                        | deploy 模板            |
| --------------------- | -------------------------- | ----------------------------------------- | ---------------------- |
| xbrl-etl              | `api` 范围，TongWeb/BES 后 | `com.hundsun.xbrl.etl.config`             | bes 分支与 `#end` 之间 |
| xbrl-systemmanagement | `api` 范围，TongWeb/BES 后 | `com.hundsun.xbrl.config`                 | bes 分支与 `#end` 之间 |
| xbrl-xbrl             | `api` 范围，TongWeb/BES 后 | `com.hundsun.xbrl.xbrl.config`            | bes 分支与 `#end` 之间 |
| xbrl-financeindex     | `api` 范围，TongWeb/BES 后 | `com.hundsun.xbrl.financeindex.config`    | bes 分支与 `#end` 之间 |
| xbrl-report           | `api` 范围，TongWeb/BES 后 | `com.hundsun.xbrl.reportservice.config`   | bes 分支与 `#end` 之间 |
| xbrl-validate         | `api` 范围，TongWeb/BES 后 | `com.hundsun.xbrl.validateservice.config` | bes 分支与 `#end` 之间 |
| xbrl-reportsubmission | `api` 范围，TongWeb/BES 后 | `com.hundsun.xbrl.submit.config`          | bes 分支与 `#end` 之间 |
