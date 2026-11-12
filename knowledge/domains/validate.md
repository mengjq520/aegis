# BC-VALIDATE：数据校验（深度版）

## 1. 边界与职责 / 不负责

**职责**：报告/实例规则校验、预检、校验规则与结果、Checker 插件体系、净值校验入口。  
**不负责**：监管侧 SOAP `validateTest*`（BC-SUBMIT）；实例主数据权威写入（BC-XBRL）。

## 2. 核心业务对象与术语

| 对象 | 存储/类型 | 含义 |
|---|---|---|
| 校验规则 | `TSC_CHECK_RULE` + `CheckRuleApi` | 规则定义 |
| 校验结果 | `TSC_CHECK_RESULT` + `CheckResultApi` | 执行结果 |
| 引擎/条件 | `TSC_CHECK_ENGINE` / `TSC_CHECK_CONDITION` / `TSC_CONDITION` | 引擎与前置条件 |
| 预检 | `TSC_PRECHECKITEM` / `TSC_PRECHECKRESULT` + `PreCheckApi` | 报送前预检 |
| 运行时报告数据 | `ReportData` / `ValidateRule` | 组装后的校验输入 |
| 扩展点 | `IChecker` / `CheckerFactory` / `CheckerCollecter` | 插件式检查 |

## 3. 关键业务能力与用例链路

### 3.1 RPC 契约（CODE_FACT）

| Api | 代表方法 |
|---|---|
| `ReportValidateApi` | `validateReport`, `validateReportList`, `validateChapter`, `validateElement`, `validateInstance*`, `netWorthValidateReport`, `validateProgress` |
| `PreCheckApi` | `listPreCheckInfo`, `checkState`, `getPreCheckResult`, `checkGradedFund`, … |
| `CheckRuleApi` | `add/update/deleteCheckRule`, `listCheckRuleByCatalogId`, `updateRuleStatus` |
| `CheckResultApi` | `getValidateResultByInnerId`, `listValidateResultByInstanceIds`, `deleteCheckResult*` |
| `CheckEngineApi` | `getAllCheckEngine`, `listCheckEngineInfo` |

另有 `ReportValidateWebService`（BestRequest 风格列表，非 `*Api` 命名）。

### 3.2 主用例：整报告校验

```text
ReportValidateController.validateReport
  → ValidateServiceImpl.validateReport
  → getReportData（XbrlDataAtom 读实例 → ReportData）
  → validateReportSingle → getValidateRule / fullReportData
  → XbrlDataAtom.upateTxbrlInstanceDirectoryBylevelCode
  → validate → validateRule（builderConditionResult 前置条件）
  → checkDealwith → CheckerFactory.getChecker → CheckerCollecter.collectResult
  → TscCheckResultAtom.delete/batchInsert → updateInstanceCheckStatus
```

### 3.3 Checker 扩展点（CODE_FACT）

`CheckerType` 路由实现含：`RequiredChecker`、`ArticulationChecker`、`GradingsumChecker`、`SyntaxChecker`、`CustomValidatorChecker`（可调 `TextAutomateCalcApi`）、`MvelChecker` 等；`checker/condition/*` 做规则前置条件。  
数据读取：`DataReaderFactory` / `XbrlDataReader`。  
可选大模型：`SyntaxChecker` + `ModelConfigProperties.modelSwitch`。

## 4. 当前承载模块

| 子工程 | 路径 | 入口 |
|---|---|---|
| api | `XBRL-BUSAREA/xbrl-validate/xbrl-validate-api` | `com.hundsun.xbrl.validate.api.*` |
| service | `.../xbrl-validate-service` | `XbrlValidateserviceApplication`；包含 `checker/` `reader/` `atom/` |
| servlet | `.../xbrl-validate-servlet` | `validateservice.XbrlStarterApp` |

## 5. 对外协作

**注入外部 Api**：  
- xbrl：`InstancebaseApi`, `InstanceDirectoryApi`, `ElementApi`, `GenerateNetApi`  
- basicdata：`FundInfoApi`, `FundAssistApi`, `ManagersApi`, `TradingCalendarApi`, …  
- financeindex：`CalcApi`, `TextAutomateCalcApi`  
- etl：`EtlDbApi`  
- systemmanagement：`SystemParamApi`, `OperLogApi`, `ProgressBarApi`, `UserLoginApi`  

**被依赖**：`xbrl-xbrl`（`ReportValidateApi`/`PreCheckApi`/`CheckResultApi`）、`xbrl-systemmanagement`（`CheckRuleApi` 等）。

**读实例表**：运行时大量读 `TXBRL_INSTANCEBASE` / 明细（`XbrlDataExtendMapper`），结果写 `TSC_*`。

## 6. 深度附录

- **Checker / 预检全量**：[`validate-checkers.md`](validate-checkers.md)（CheckerType↔类、condition、PreInspectionNumber、工厂伪代码）
- **分发图**：`../diagrams/checker-dispatch.mmd`

## 7. 证据清单与待确认

**证据**：上述 Api/Service/Checker；mapper 中 `TSC_*`；BUSAREA CLAUDE；附录枚举源码。  
**待确认**：部署名 `xbrl-validateservice` vs 仓库目录；大模型校验默认开关；生产规则表中各 CheckerType 占比。
