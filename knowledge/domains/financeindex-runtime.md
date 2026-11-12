# BC-FINIDX：运行时计算与 funclib（深度附录）

> `XBRL-BUSAREA/xbrl-financeindex/xbrl-financeindex-service`

## 1. InitMvelMap 注册表（CODE_FACT）

`init/InitMvelMap.java`（`ApplicationRunner`）：`getBean` → `beanMap[beanName]=instance`。

| MVEL key | 类 |
|---|---|
| `baseFunc` | `funclib.BaseFunc` |
| `datasetFunc` | `funclib.DatasetFunc` |
| `datasetFuncForFa3` | `funclib.DatasetFuncForFa3` |
| `defaultValueFunc` | `funclib.DefaultValueFunc` |
| `customDatasetFunc` | `funclib.CustomDatasetFunc` |
| `textAutomateFunc` | `funclib.TextAutomateFunc` |
| `secondDataSetFunc` | `funclib.SecondDataSetFunc` |
| `netWorthFunc` | `funclib.NetWorthFunc` |

表达式形如：`datasetFunc.xxx(...)`。

## 2. 计算 Provider 链

```text
CalcApi.calcIndexSet
  → CalcServiceImpl.calcIndexSet
  → IndexSetCalcProvider.calcIndexSetByDim
       → DimCalcProvider.calcDim（维度 MVEL → List<Map>）
       → 每行 IndexCalcProvider.calcIndex（指标表达式 + beanMap + MVEL.eval）
```

| Provider | 关键方法 |
|---|---|
| `IndexCalcProvider` | `calcIndex`, `indexPreview` |
| `DimCalcProvider` | `calcDim` |
| `IndexSetCalcProvider` | `calcIndexSetByDim` |

## 3. CalcApi 落地分流

| 方法 | 落点 |
|---|---|
| `calcIndexSet` / `calcSqlSet` / `getReportDataSetPreview` | `CalcServiceImpl`（前两者经 Provider/SQL） |
| `getTaSalesPeriod` | `DatasetFuncServiceImpl` |
| `autoNetWorthDeduce` | `XbrlJjjzbxTmpServiceImpl` |
| `calculateAllIndexDetail` | `CalculateAllIndexDetailServiceImpl` |
| 期限/利润/增值税/结算等多数 | **直接** `DatasetFunc` / `DatasetFuncForFa3` / `DefaultValueFunc` / `NetWorthFunc` |

结论：CalcApi 大量方法是 **funclib 门面**，不是厚 Service。

## 4. funclib / strategy 职责

**Func**：Base 工具；Dataset 主库；FA3 税；默认值；客户自定义；文字自动化条件（调 `XbrlTextAutomateApi`）；二次数据集；净值。

**strategy/networthperf**：`NetWorthPerfFactory` → `NormalNetWorthPerf` / `MonetaryNetWorthPerf`（投资属性=5）。  
**strategy/assetplaninvestment**：商行理财/信托/基金/保险/券商/期货资管/私募/未备案合伙等文案模板（type 1–8）。

## 5. 文字自动化通配符顺序（CODE_FACT）

入口常：`TextAutomateReplaceServiceImpl.normalWildcardReplace`

1. 拉实例/产品信息  
2. `DatasetFunc.defaultValueWildcardReplace`（大量 `$…$`）  
3. 其子链：`gradeLoopWildcardReplace` → `eleValueWildcardReplace`  
4. `dealDateOffsetWildcardReplace`（自然日→交易日）  
5. `userDefinedValueWildcardReplace`（查通配符定义 → `DataSetService.getExcuteSqlResult`）

`TextAutomateCalcServiceImpl.calcActualValue`：**不做** `$` 通配符；只做脚本内 `${MVEL}` / SQL 变量替换后执行。

## 6. 证据

`InitMvelMap`、三 Provider、`CalcController`、`TextAutomateReplaceServiceImpl`、`DatasetFunc`、strategy 包。
