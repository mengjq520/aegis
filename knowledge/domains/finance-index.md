# BC-FINIDX：财务指标（深度版）

## 1. 边界与职责 / 不负责

**职责**：指标/指标集/数据集/数据源/维度的元数据与计算；MVEL + 函数库求值；文字自动化通配符替换；部分净值/税务等专项计算 API。  
**不负责**：实例结构权威、报告版式、监管报送。

## 2. 核心业务对象与术语

| 对象 | 表/类型 | 含义 |
|---|---|---|
| 指标 | `TSI_INDEX` / `IndexApi` | 指标定义与表达式 |
| 指标集 | `TSI_INDEX_SET` (+ field) / `IndexSetApi` | 报告维度下的指标集合 |
| 数据集 | `TSI_DATA_SET` (+ field) / `DataSetApi` | SQL/取数定义 |
| 数据源 | `TSI_DATA_SOURCE` / `DataSourceApi` | 连接信息 |
| 维度 | `TSI_DIM_INFO` / `DimInfoApi` | 计算维度 |
| 参数 | `TSI_INDEX_PARAM_INFO` | 指标参数 |
| 计算总线 | `CalcApi` + `IndexSetCalcProvider` / `IndexCalcProvider` / `DimCalcProvider` | 编排求值 |
| 函数库 | `funclib/*` + `InitMvelMap` | MVEL 可调用 Bean |

## 3. 关键业务能力与用例链路

### 3.1 RPC 契约摘要（CODE_FACT）

| Api | 能力重心 |
|---|---|
| `CalcApi` | `calcIndexSet`, `calcSqlSet`, `calculateAllIndexDetail`, `autoNetWorthDeduce`, 多项明细/税务/期限计算，预览 `getReportDataSetPreview` |
| `IndexApi` | 指标 CRUD、`previewIndex`、`buildIndexExpression`、`getIndexFunc` |
| `IndexSetApi` | 报告数据集/指标集维护与参数 |
| `DataSetApi` | 数据集树、字段、预览、`getExcuteSql` |
| `DataSourceApi` | 数据源 CRUD、`connectionTest` |
| `DimInfoApi` | 维度与参数 |
| `TextAutomateCalcApi` | `calcActualValue` + 多类 wildcardReplace |
| `ExportDetailDateApi` / `IndexParamInfoApi` | 导出日期、参数查询 |

### 3.2 主用例：指标集计算

```text
CalcController.calcIndexSet
  → CalcServiceImpl.calcIndexSet
  → IndexSetCalcProvider.calcIndexSetByDim
  → DimCalcProvider.calcDim（MVEL + TsiDimInfo）
  → IndexCalcProvider.calcIndex（表达式替换 + MVEL.eval + InitMvelMap.beanMap）
  → List<Map<String,Object>>
```

被 `xbrl-xbrl` 的 `CalculateServiceImpl` / `AsyncCalculateServiceImpl` 经 `CalcApi` 调用后，结果写回实例明细。

### 3.3 扩展点

- 预览族：`previewIndex`、`getDataSetPreview`、`getDataSetExcutePreview`、`getReportDataSetPreview`
- `funclib`：`DatasetFunc`、`NetWorthFunc`、`TextAutomateFunc` 及 strategy 包
- Web 补充：`TxbrlJjjzbxTmpWebService`、`InternalStatisticWebService`
- 估值相关：`ValuationInterfaceServiceImpl` 等（外部估值接口线索）

## 4. 当前承载模块

| 子工程 | 入口 |
|---|---|
| api / service / servlet | `FinanceIndexApplication`；`financeindex.XbrlStarterApp` |

包：`controller`、`service/impl`、`atom`、`funclib`、`init`、`mapper`。

## 5. 对外协作

**注入**：大量 `basicdata.*Api`、`InstancebaseApi`/`ElementApi`/`XbrlTextAutomateApi`、`SystemParamApi`/`SystemConfigApi`、`EtlDbApi`、部分 customindex 扩展 Api。  
**被依赖**：`xbrl-xbrl`、`xbrl-validate`、`xbrl-etl`（Gradle 有 financeindex-api；etl Java 侧引用需按场景核）。

**核心表**：`TSI_INDEX*`、`TSI_DATA_*`、`TSI_DIM_INFO`、`TXBRL_INDEX_RULE`；计算时常读 `TXBRL_INSTANCEBASE` 及大量 `TMP_*` / 业务临时表。

## 6. 深度附录

- **运行时 / funclib / 通配符链**：[`financeindex-runtime.md`](financeindex-runtime.md)
- InitMvelMap 8 个 bean、CalcApi 分流表、净值/资管 strategy 清单均在附录

## 7. 证据与待确认

**证据**：`CalcApi`/`IndexApi`/`DataSetApi`；`IndexSetCalcProvider`；`funclib`；`InitMvelMap`；附录源码路径。  
**待确认**：Mongo/Redis 测试路径是否生产启用；`xbrl-etl` 对 financeindex-api 的实际 Java 引用点。
