# 业务能力与限界上下文总览（深度版）

## 系统一句话

以 **BC-XBRL（33 个 Api / ~240 方法）** 为编排中枢：创建与维护 `txbrl_instance*`，经 **BC-FINIDX** 计算回写明细，经 **BC-VALIDATE**（Checker 插件）质检，经 **BC-REPORT** 直读库导出，经 **BC-SIGN** 签名，经 **BC-SUBMIT** SOAP 报送；**BC-MID** 提供 ETL/基础数据/参数/比对。

## 限界上下文清单

| context_id | 名称 | 类型 | 契约量级（CODE_FACT） | 承载 |
|---|---|---|---|---|
| BC-WEB | Web 门户 | SUPPORTING | Vue/Node | `XBRL-WEB` |
| BC-SUBMIT | 报送 | CORE | `SubmitApi` 6 方法 + SOAP 扩展 | reportsubmission |
| BC-XBRL | 核心 | CORE | 33 Api ≈240 方法 | xbrl-xbrl |
| BC-REPORT | 导出 | CORE | 3 Api（导出面大） | xbrl-report |
| BC-VALIDATE | 校验 | CORE | 5 Api + Checker 插件 | xbrl-validate |
| BC-FINIDX | 指标 | CORE | 9 Api + MVEL funclib | financeindex |
| BC-SIGN | 签章 | SUPPORTING | `SignApi` 4 方法 | xbrl-sign |
| BC-OFFICE | Office | GENERIC | Flask 3 路由 | xbrl-office |
| BC-MID | 中台 | SUPPORTING | etl 多 Api；sysmgmt ≈78 Api | MIDAREA |
| BC-APOLLO | 配置模板 | GENERIC | 脚本/模板 | xbrl-apollo |

## 业务能力地图（含实现锚点）

| capability_id | 能力 | 锚点（类/Api） | 承载 |
|---|---|---|---|
| CAP-INSTANCE | 实例生命周期 | `InstancebaseApi.saveInstancebase` / `InstanceServiceImpl.generateInstance` | xbrl-xbrl |
| CAP-CALC | 计算编排 | `CalculateApi` → `CalcApi` | xbrl + financeindex |
| CAP-AUTOREPORT | 自动报告状态机 | `AutoReportConsumeJob` → `performTask` | xbrl-xbrl |
| CAP-SUBMIT | 监管报送 | `SubmittedServiceImpl` → `SubmitApi` → SOAP | xbrl + submission |
| CAP-VALIDATE | 规则校验 | `ReportValidateApi` → `CheckerFactory` | validate |
| CAP-INDEX | 指标引擎 | `CalcApi.calcIndexSet` → MVEL Providers | financeindex |
| CAP-EXPORT | 导出预览 | reportservice.`InstancebaseApi.previewHtm/pdfExport…` | report |
| CAP-SIGN | 数字签名 | `SignApi` → `XbrlSigner` | sign |
| CAP-ETL | 抽转监控 | `EtlJobApi.manualExe` → JobEngine | etl |
| CAP-BASICDATA | 产品/参数 | `FundInfoApi` / `SystemParamApi` | systemmanagement |
| CAP-COMPARE | 比对 | `CompareCoreServiceImpl` + Python | compare + moduleapp |

## 主协作链路（已用调用链核实）

```text
门户
  → InstancebaseApi.saveInstancebase / CalculateApi
  → CalcApi（指标）写回 instance_detail
  → ReportValidateApi（Checker）→ TSC_CHECK_RESULT
  → reportservice.InstancebaseApi（预览/导出，直读 TXBRL_*）
  → SignApi（可选）
  → SubmittedApi/SubmittedServiceImpl → SubmitApi → SOAP

定时：AutoReportConsumeJob 串联 extract→newReport→calc→validate→submit

中台：EtlJobApi.manualExe 抽数/转换；SystemParam/FundInfo 被几乎所有域引用
```

## 同名陷阱（必读）

| 名字 | 模块 A | 模块 B |
|---|---|---|
| `InstancebaseApi` | `com.hundsun.xbrl.xbrl.api`（实例 CRUD/生成） | `com.hundsun.xbrl.reportservice.api`（导出/预览） |
| validateTest | VALIDATE 业务校验 | SUBMIT 协会 SOAP `validateTest*` |

## 时序 / 分发图索引

| 图 | 文件 |
|---|---|
| 创建+计算 | `diagrams/seq-create-calc.mmd` |
| 自动报告→报送 | `diagrams/seq-autoreport-submit.mmd` |
| 整报告校验 | `diagrams/seq-validate.mmd` |
| 手动 ETL | `diagrams/seq-etl.mmd` |
| Checker 分发 | `diagrams/checker-dispatch.mmd` |
| 前端 GSV 映射 | `diagrams/gsv-frontend-map.mmd` |

## 产品文档口径（必读补丁）

IT 限界上下文以本文件为准；**商品定位、监管业务面、管理人/托管双路径、定稿/审核、FISP** 以产品文档吸收篇为准：

→ [`product-document-kb.md`](product-document-kb.md)

要点：DRS6.0 = 信息披露与监管报送；**信披报告轨** + **监管报表/FISP 轨** 并存；勿把系统缩成「仅托管 XBRL」。

## 深度附录索引

| 主题 | 文件 |
|---|---|
| 产品 Documents 知识 | `domains/product-document-kb.md` |
| Checker/预检全量 | `domains/validate-checkers.md` |
| funclib/MVEL 运行时 | `domains/financeindex-runtime.md` |
| 前端 GSV | `domains/web-portal.md` |

## 附录：未独立成篇

- **xbrl-apollo**：部署/Apollo 模板；非业务 Java  
- **xbrl-webservice**：SOAP 桩；本仓未 Gradle 引用  
- **xbrl-smooth-tool**：平滑迁移；与 `datamigration` 边界待确认  
- **xbrl-dependency-starter**：依赖 BOM  

## 待确认汇总

见 [`../README.md`](../README.md)。
