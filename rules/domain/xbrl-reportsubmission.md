---
description: xbrl-reportsubmission、报送、更正公告、预校验
alwaysApply: false
---

# xbrl-reportsubmission

未写出的不是闸门。

- 【强制】本模块承载连通性测试、实例校验、预校验、日报查询、PDF 预览、XBRL/PDF 报送与更正公告报送；禁止按单纯文件上传实现。
- 【强制】按基金代码 + 日期驱动的 XB3 报送，必须同时检查 XB3 分支，禁止只改通用报送接口。
- 【强制】`/uploadPDFCorrect`、`/uploadXBRLCorrect` 视为更正公告，必须同时关注原公告、改正公告、XBRL 附件三者参数关系，禁止当首次报送改。
- 【强制】`getDailyReport`、`getReportPDF` 属于日报查询/预览链路，禁止归入最终报送链路。
- 【强制】`validateTest` 是实例校验，`validateTestUpgrade` 是预校验/升级校验，禁止合并语义。
