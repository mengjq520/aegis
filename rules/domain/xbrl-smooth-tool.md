---
description: xbrl-smooth-tool、迁移、XBRL3
alwaysApply: false
---

# xbrl-smooth-tool

未写出的不是闸门。

- 【强制】迁移能力必须覆盖单条、指定集合、全量三种粒度，禁止只补其中一种入口。
- 【强制】报表/历史报告迁移必须先确认驱动维度（目录、年份、产品、日期区间），禁止默认按单一维度实现。
- 【强制】改 DAO 行为必须同时改齐该业务点下 Oracle/MySQL/PostgreSQL mapper，禁止只改一份。
- 【强制】字段迁移、基金辅助信息迁移、历史数据补迁必须打通 controller + service + `dao/xbrl3` + 目标侧 mapper，禁止只改一层。
