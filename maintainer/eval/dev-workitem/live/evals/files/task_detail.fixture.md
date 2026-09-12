# 规范化工作项事实（fixture，禁止再次查询）

| 字段                | 值                                                          |
| ------------------- | ----------------------------------------------------------- |
| id                  | T202609100877                                               |
| type                | 任务单                                                      |
| title               | 为 actuator 暴露 Prometheus 指标                            |
| status              | 待启动                                                      |
| priority            | 中                                                          |
| owner               | mengjq                                                      |
| acceptance_criteria | 1. `/actuator/prometheus` 可访问；2. 关键业务指标有 counter |

## 描述摘要

在现有 Spring Boot 服务增加 Micrometer Prometheus registry，并确保不影响现有 health 端点。
