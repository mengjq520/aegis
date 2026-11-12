# BC-XBRL：XBRL 核心处理（深度版）

> 证据以 `XBRL-BUSAREA/xbrl-xbrl` 源码为准（api/service/servlet）。

## 1. 边界与职责 / 不负责

**职责**

- 实例全生命周期：创建、目录/上下文生成、明细编辑、锁定/复核、XML/Zip/PDF 生成
- 计算编排（调用财务指标引擎写回明细）
- 自动报告任务编排（抽数→建报→计算→校验→报送）
- 模板/元素/目录/权限/基准/净值日报等配置与业务
- 作为编排中枢，经 `@CloudReference` 调用报送/校验/指标/ETL/基础数据/系统管理/报告导出/签章相关能力

**不负责**

- 监管 SOAP 传输实现（`SubmitApi` / Hutool SoapClient 在 FUNCAREA）
- Checker 规则引擎内部实现（BC-VALIDATE）
- MVEL 指标公式求值主体（BC-FINIDX）
- Word/PDF 版式渲染主体（BC-REPORT 的 preview/export；本域有 word 相关包但导出 RPC 在 report）

## 2. 核心业务对象与术语

| 术语 | 类型/表 | 含义 |
|---|---|---|
| 实例主表 | `txbrl_instancebase` / `InstancebaseDto` / `XbrlInstancebaseVo` | 一份报告实例 |
| 实例明细 | `txbrl_instance_detail` / `InstanceDetailDto` | 元素取值与计算回写 |
| 实例目录 | `txbrl_instance_directory` | 章节树与计算范围 |
| 上下文 | `txbrl_instance_context` | 期间/实体等 XBRL context |
| 元素/模板 | `txbrl_element_info` / `txbrl_template_*` | 元数据与模板结构 |
| 自动报送任务 | `txbrl_auto_report_task` / `log` | 定时自动报告状态机 |
| 计算入参 | `CalculateDto` | 实例、章节、覆盖标记 |
| 报送配置 | `SubmittedConfigDto` | 证联网地址/证书等（配置侧） |

## 3. 关键业务能力与用例链路

### 3.1 RPC 契约规模（CODE_FACT）

`xbrl-xbrl-api/.../api/service/*Api.java`：**33 个接口**，约 **240** 个 public 方法。实现位于 `xbrl-xbrl-service/.../controller/*Controller`（`implements *Api`）。另有 `service/.../api/*WebService` 面向页面 BFF（约 40+），不计入上述 33。

**能力簇（按 Api 归类）**

| 簇 | 代表 Api |
|---|---|
| 实例主链 | `InstancebaseApi`, `InstanceDetailApi`, `InstanceDirectoryApi`, `InstanceContextApi`, `InstanceLockedApi`, `InstanceVerifyApi`, `InstanceCheckApi`, `InstanceImageApi`, `InstanceJjfjxxApi`, `InstanceCustomApi`, `TrusteeInstancebaseApi` |
| 计算/净值 | `CalculateApi`, `GenerateNetApi`, `ComputeInstanceDetailApi` |
| 模板/元素 | `TemplateApi`, `ElementApi`, `ElementCheckApi`, `ElementInheritApi`, `CatalogInfoApi` |
| 自动/报送 | `AutoReportApi`, `SubmittedApi` |
| 指标/图表/权限 | `CustomIndex*Api`, `BenchmarkApi`, `FundBenchmarkApi`, `ChartDetailApi`, `ReportPermissionApi`, `XbrlTextAutomateApi` |

`InstancebaseApi` 关键方法（节选）：`saveInstancebase`、`getInstancebase*`、`generateXml`/`generateZip*`、`deleteInstanceBase`、升级检查 `upgradeCheck*`、养老相关 `pension*`。

### 3.2 用例 A：创建实例（生成报告）

```text
InstancebaseController.saveInstancebase
  → InstanceServiceImpl.generateInstance(InstancebaseDto)
  →（异步）InstancebaseServiceImpl.generateInstance(...)
  → generateInstancebase
  → jjfjxxService.generateInstanceJjfjxx
  → directoryService.generateInstanceDirectory
  → contextService.generateContext
  → inheritService / inheritCommentService / instanceInheritCustomService（上期继承）
  → 若 autoComplate：CalculateServiceImpl.calculate(..., NEW_BUILT, ...)
```

### 3.3 用例 B：计算写回明细

```text
CalculateController.calculate(CalculateDto)
  → CalculateServiceImpl.calculate / calculateChapterOrElement
  → calculateIngress → calInstanceDirectory*（权限/锁定过滤）
  → instanceCalc / newInstanceCalc
  → AsyncCalculateServiceImpl.asyncCalc
  →【跨域】financeindex.CalcApi
  → saveNewInstanceDetail 写回 txbrl_instance_detail
```

### 3.4 用例 C：自动报告状态机 → 一键报送

```text
AutoReportConsumeJob.execute
  → AutoReportServiceImpl.timedExecutionTask
  → autoReportAtom.getAutoReportTask
  → performTask 阶段：
       extractData → newReport → calculationReport → validationData → … → submit
  → submit → SubmittedServiceImpl.oneKeySubmit(isAutoReport=true)
  →【跨域】submit.SubmitApi.oneKeySubmit
  → submittedAtom.addSubmittedReturnlog → updateInstanceSubmitState
```

手动一键报送：`SubmittedController.oneKeySubmit` → 同 `SubmittedServiceImpl`（配置校验、打包、调 `SubmitApi`）。

### 3.5 用例 D：明细编辑

```text
InstanceDetailController.saveInstanceDetail
  → InstanceDetailServiceImpl.saveInstanceDetail
  → NewInstanceBaseMapper.selectById（定稿/存在校验）
  → saveInstanceDetailLogList → saveInstanceDetailList
  → InstanceDetailAtom.insertOrUpdate/delete（txbrl_instance_detail）
```

## 4. 当前承载模块

| 子工程 | 路径 | 入口 |
|---|---|---|
| api | `XBRL-BUSAREA/xbrl-xbrl/xbrl-xbrl-api` | `com.hundsun.xbrl.xbrl.api.{service,domain}` |
| service | `.../xbrl-xbrl-service` | `XbrlApplication`；主包 `com.hundsun.xbrl.xbrl.*` + `taimport` |
| servlet | `.../xbrl-xbrl-servlet` | `XbrlStarterApp` |

### 4.1 Service 包结构（CODE_FACT）

| 包 | 职责 |
|---|---|
| `controller` | 实现 `*Api` / HttpController |
| `service` / `impl` / `impl/{open,rpc,tafile,textautomate,messagequeue}` / `word` | 业务实现与适配 |
| `atom` | 持久化组合原子 |
| `mapper` / `mapping` | MyBatis |
| `domain` / `bean` | 内部 DTO/VO/穿透等 |
| `job` / `listener` | Quartz（如 `AutoReportConsumeJob`）、事件 |
| `taimport` | TA 导入子域 |
| `expose` | 对外暴露（如估值 `XbrlNetExposeApi`） |
| `api` | 页面 WebService（非 xbrl-xbrl-api） |

## 5. 对外协作

### 5.1 注入的外部 Api（`@CloudReference`，CODE_FACT）

| 来源 | Api |
|---|---|
| basicdata（systemmanagement-api） | `FundInfoApi`, `FundAssistApi`, `FundGradeInfoApi`, `ManagersApi`, `TradingCalendarApi`, `TrusteeShipApi`, `ValuationApi`, `TextAutomateApi`, … |
| financeindex | `CalcApi`, `DataSetApi`, `ExportDetailDateApi`, `TextAutomateCalcApi` |
| etl | `EtlDbApi`, `EtlJobApi`, `EtlLogApi`, `EtlMonitorApi` |
| systemmanagement | `SystemParamApi`, `OperLogApi`, `ProgressBarApi`, `DictApi`, `LicenseSourceApi`, `OmcAdapterApi`, `TsReviewSettingsApi`, … |
| validate | `ReportValidateApi`, `CheckResultApi`, `PreCheckApi` |
| submit | `SubmitApi` |
| reportservice | `ReportConfigApi`, `MsOfficeApi`, `InstancebaseApi`（**reportservice 包，与本域同名不同模块**） |
| monitor | `MonitorApi` |

### 5.2 核心表 Top（mapper XML 命中频次，CODE_FACT）

| 频次约 | 表 |
|---|---|
| 138 | `txbrl_instancebase` |
| 89 | `txbrl_instance_detail` |
| 49 | `txbrl_instance_directory` |
| 39 | `txbrl_element_default` |
| 36 | `txbrl_element_info` |
| 35 | `txbrl_template_detail` |
| 31 | `txbrl_instancebase_xml` |
| 30 | `txbrl_instance_context` / `txbrl_instance_detaillog` |
| 27/24 | `txbrl_auto_report_task` / `txbrl_auto_report_log` / `txbrl_template_info` / `txbrl_catalog_info` |

权威归属：**实例/目录/上下文/模板元素** 由本上下文维护；指标值由 FINIDX 计算后写回本域明细；校验结果在 VALIDATE 的 `TSC_*` 表。

## 6. 证据清单与待确认

**证据路径**

- `xbrl-xbrl-api/.../api/service/*Api.java`
- `xbrl-xbrl-service/.../controller/*Controller.java`
- `.../service/impl/InstancebaseServiceImpl`, `CalculateServiceImpl`, `AutoReportServiceImpl`, `SubmittedServiceImpl`
- `.../resources/mapper/**/*.xml`
- `XBRL-BUSAREA/CLAUDE.md`

**待确认**

- 本域 `word/` 与 `xbrl-report` preview 的最终职责切分
- `reportservice.InstancebaseApi` 与本域 `InstancebaseApi` 在运行时的调用场景边界
- api 依赖版本 25.x/26.x 混用策略
