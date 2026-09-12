---
id: actuator-prometheus-incremental
source: T202609100877,T202609101066,T202609102595,T202609102596
applicability: Java/Spring Boot 服务模块尚无 /actuator/prometheus，且只需依赖加配置、不改业务代码
related_capability: none
evidence: sha256:88345611129591757405e8051fc28fa14c8a7df17b9427df18468df6047b1509,sha256:c20d02a47960001295f20c08b144f43a48a3045321851cc4366103181dc66c62,sha256:c3ffb74fca4964f20cf60ff6d338c1c48ce7c4cb4ffe0941d300dc4a1bcaa75a,sha256:bb34acf982f410fe8d05c32442b70b68ab85b1a75c22b39eaa618af398bfe342
status: active
expiry: 2027-03-11
---

# Spring Boot 模块用 BOM 增量接入 Actuator Prometheus

适用条件：模块已有 Spring Boot 与依赖 BOM；验收是编译通过或本机 `/actuator/prometheus` 与 `/actuator/health` 返回成功；不接 CAT、不改日志、不改业务代码。

已验证做法：

- 只改该模块 `build.gradle` 与 `application.properties`：增加 `spring-boot-starter-actuator` 与 `micrometer-registry-prometheus`，不写版本号，交给已有 BOM。
- `management.endpoints.web.exposure.include` 只暴露 `prometheus,health,info`。
- 先在一个模块验证通过，再把同一写法复用到同方案模块，不另起一套依赖或配置。
- 若打包读取 `deploy/template/application.properties`，必须与 `src/main/resources` 同步同一组 management 配置。
- 不接 CAT、不改 Log4j2、不改业务 Java、不加自定义业务指标。

已拒绝做法：

- 手写依赖版本号。
- 扩大暴露端点，或当新监控体系另写一套配置。
- 把本页当成框架 Skill 去进化 `git-commit` 或其它无关能力。

证据：只写标识与 hash，不贴完整轨迹。
