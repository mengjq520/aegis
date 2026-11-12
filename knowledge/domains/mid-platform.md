# BC-MID：中台能力（深度版）

## 1. 边界与职责 / 不负责

**职责**：ETL 抽转监控、基础数据与系统参数、比对、Excel 库、传输工具、数据迁移。  
**不负责**：实例编排中枢、监管 SOAP、指标公式引擎主体。

---

## 2. xbrl-etl（深度）

### 2.1 RPC 契约簇

`EtlJobApi`（任务 CRUD/手动执行/进度/快速作业…）、`EtlDbApi`（库连接与估值相关查询）、`EtlPlanApi`、`EtlMonitorApi`、`EtlLogApi`、`EtlFiledirApi`、`InterfaceSysCustomApi`、`TransformApi`/`TransformOptimizeApi`、`MonitorApi`。

### 2.2 包结构

- `com.hundsun.xbrl.etl`：JobEngine / Extract Runner / JobConfig  
- `com.hundsun.xbrl.transform`：`TransformJobServiceImpl`、`TransformDataJob`、`StepHandlerRegistry`  
- `com.hundsun.xbrl.monitor`：估值监控 Quartz 任务  

### 2.3 主用例：手动 ETL

```text
EtlJobApi.manualExe
  → EtlJobServiceImpl.manualExe（FundInfoApi 解析 fundIds，组装 JobConfig）
  → JobEngine.triggerJob → Quartz EtlJob.execute
  → EtlLogAtom.initLog → AbstractRunner 线程池抽取
  →（有转换计划）TransformApi.startTransform → TransformDataJob 步骤链
  → 成功 → TsReviewSettingsApi.checkFundReviewData
```

### 2.4 关键表

`tsd_etl_job` / `tsd_etl_plan` / `tsd_etl_job_plan` / `tsd_etl_log` / `tf_etldb` / `tsd_etl_filedir*` / `tsd_extract_*`；转换 `tsd_transform_*`；监控 `tsd_monitor_*` / `valuation_*`；落地 `tb_fundinfo` 等。

### 2.5 交叉依赖

注入 **systemmanagement-api** 的 basicdata/系统 Api（`FundInfoApi`、`SystemParamApi`、`TsReviewSettingsApi`…）。  
对 BUSAREA：源码侧未见 `@CloudReference` 到 xbrl/validate/report；Gradle 含 `xbrl-financeindex-api` 但 Java 引用待确认。

---

## 3. xbrl-systemmanagement（深度）

### 3.1 双包 Api

- `systemmanagement.api.service`（约 11）：`SystemParamApi`、`OperLogApi`、`DictApi`、`UserLoginApi`、`ProgressBarApi`、`LicenseSourceApi`、`OmcAdapterApi`、`TsReviewSettingsApi`、`ReviewFieldApi`、`UserFundDimensionApi`…  
- `basicdata.api.service`（约 67）：`FundInfoApi`（方法极多）、`TradingCalendarApi`、`ManagersApi`、`TrusteeShipApi`、证券/回购类 CRUD、`TextAutomateApi`、`ForXbrlCalculateApi` 等  

合计约 **78** 个 Api 接口文件。

### 3.2 主用例线索

产品维护：`FundInfoApi.add/saveFundInformation` → `FundInfoServiceImpl` → `tb_fundinfo` 等 → 操作日志/License；可联动 ETL 任务树。  
全平台高频读：`SystemParamApi.getSystemParamValue`。

### 3.3 关键表

`tb_fundinfo` / `tb_fundassistant` / `tb_fundgradeinfo` / `tb_managers`；`ts_system_param`；`xbrl_oper_log*`；`ts_review_*`；`txbrl_progress_bar`；`ts_user_fund_dimension`。

### 3.4 与 BUSAREA

`@CloudReference`：`AutoReportApi`、`ReportPermissionApi`、`InstancebaseApi`、`FundBenchmarkApi`（xbrl-xbrl-api）；`CheckRuleApi`（validate-api）；`EtlJobApi`（本生态）。另依赖 `xbrl-excel`。

---

## 4. xbrl-compare（摘要加深）

- 单 service；`XbrlCompareWebService` + HTTP `/upload`  
- `CompareServiceImpl` → `CompareCoreServiceImpl` + REST 调 **Python 比对服务**  
- 表：`XBRL_COMPARE*`（RESULT/DETAIL/CONFIG/INDEX/SCHEME/TRANSFORM…）  
- **无** BUSAREA Api 注入；前端线索 `xbrl-web-moduleapp`

## 5. xbrl-excel / transfer / datamigration / common

- **excel**：库；`excelimport`/`excelexport`；被 report/systemmanagement 使用  
- **transfer**：运维向 `TransferApplication`；未依赖 common  
- **datamigration**：`DatamigrationApplication` + Runner；与 `smooth-tool` 边界待确认  
- **common**：公共库；无启动类  

## 6. 产品文档补丁（DOCUMENT_FACT）

详见 [`product-document-kb.md`](product-document-kb.md) §11。

| 点 | 文档事实 |
|---|---|
| 采集三形态 | 估值 DTL = DB；TA = TXT 文件；资讯 = DBF 文件 |
| 变动监控 | 监控 DTL 业务流水/财务表变动（返账），可重采；首页「估值数据变动监控」 |
| 运维进程名 | 除 etl/systemmanagement 外，现场还有 `xbrl-data-transform`、`xbrl-basicdata` 进程名 |
| 文字自动化 | basicdata 侧有 `TextAutomateApi`（CODE）↔ 产品「文字自动化方案配置」（DOC） |
| 上游接口目录 | D2 `01.数据接口管理`：估值多版本/TA/资讯/赢时胜/投资/人行 DC 等 | 
| TID staging | `TID_ODS_60_*` / `TID_FA30_*` / `TID_JYFW_*`：外部→接口表→TB_ |
| TSI 指标平台 | `TSI_DATASET*` / `TSI_INDEX*`：增值自定义指标 SQL |
| 技术归档 | `TXBRL_*_ARCH`、`XBRL_OPER_LOG_ARCH`：XML/校验/操作日志归档表 |

详见 [`product-document-kb.md`](product-document-kb.md) §26～28。

## 7. 证据与待确认

见各节；总待确认：financeindex-api 在 etl 的实际引用、compare↔前端契约、smooth-tool vs datamigration、transfer 空 Runner、compare/transfer 与 common 依赖落差、`xbrl-data-transform`/`xbrl-basicdata` 与仓目录精确映射、`*_ARCH` 写入时机与保留策略。
