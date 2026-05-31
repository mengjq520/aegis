# 未匹配参数归因报告

## 1) 总体统计

- 参数总数: **206**
- 参数使用位置总数: **352**
- 已匹配位置数: **147**
- 未匹配位置数: **205**
- 未匹配参数码数(去重): **136**
- 匹配率(按位置): **41.76%**

## 2) 维度分布

### 2.1 按模块分布（Top 10）

| 模块 | 未匹配位置数 |
|---|---:|
| xbrl-financeindex | 105 |
| xbrl-xbrl | 86 |
| xbrl-report | 12 |
| xbrl-validate | 2 |

### 2.2 按调用类型分布

| 调用类型 | 未匹配位置数 |
|---|---:|
| enum_call | 94 |
| direct_call | 85 |
| constant_ref | 20 |
| xml | 6 |

### 2.3 按类分布（Top 10）

| 类名 | 未匹配位置数 |
|---|---:|
| DatasetFuncServiceImpl | 43 |
| DatasetFunc | 37 |
| InstancebaseServiceImpl | 34 |
| NetWorthFunc | 25 |
| CalculateServiceImpl | 12 |
| InstanceDirectoryServiceImpl | 6 |
| - | 6 |
| ExcelExportCallable | 6 |
| InstanceJjfjxxServiceImpl | 5 |
| InstanceInheritCommentServiceImpl | 5 |

### 2.4 按参数码分布（Top 20）

| 参数码 | 未匹配位置数 |
|---|---:|
| BU_REP_XBRL_GICSORBICS | 6 |
| BU_REP_XBRL_LLFXCKQXHFFS | 5 |
| SYS_XBRL_SFSLJYQMJY | 5 |
| BU_REP_XBRL_GLRQXGMJJYJZFQKTJJWQS | 4 |
| BU_REP_XBRL_LLFXCKZQQSKSFBHQH | 4 |
| SYS_XBRL_BZLYSJCSQSJHZHQYSMRZ | 4 |
| SYS_XBRL_JJCPZLGYFJCPBSFS | 4 |
| SYS_XBRL_SMEXCELBZGS | 4 |
| BU_REP_XBRL_DQGGSFJCLSCWSJ | 3 |
| BU_REP_XBRL_GMSFQYGZZQQSKJK | 3 |
| BU_REP_XBRL_HBJJLRFPQKQZKJ | 3 |
| BU_REP_XBRL_PJSYQXFBBLSFTJLX | 3 |
| BU_REP_XBRL_QMJZWLJZZZLQZKJ | 3 |
| BU_REP_XBRL_30TNSFBHNHGJYFY | 2 |
| BU_REP_XBRL_BGQNZQHGRZYESFBHJDM | 2 |
| BU_REP_XBRL_BGSFZSSHBG | 2 |
| BU_REP_XBRL_BQWSXSYSFJQDJZFJS | 2 |
| BU_REP_XBRL_BQWSXSYSFJQZGFJS | 2 |
| BU_REP_XBRL_CDQXYPJCDQHFGZ | 2 |
| BU_REP_XBRL_CDQXYPJSFBHGZD | 2 |

### 2.5 按方法名分布（Top 20）

| 方法名 | 未匹配位置数 |
|---|---:|
| - | 21 |
| exportCommissionPaymentDetails | 10 |
| privateSecuritiesNetGrowthRate | 8 |
| avgRemainingMaturityDetail | 5 |
| getThirdLevelDataByDate | 5 |
| unratedOrGeneralGradedUnrealizedIncome | 4 |
| getShortTermUnratedBondType | 4 |
| getLongTermUnratedBondType | 4 |
| assembleJjfjxx | 4 |
| sheetDeal | 4 |
| avgRemainingMaturityFlowDetail | 3 |
| getBondRepurchaseDetailFile | 3 |
| specialTreatmentDetail | 3 |
| checkIfNotInherit | 3 |
| processDistributableProfit | 3 |
| liquidationOfSecuritiesPayable | 3 |
| getSecuritiesSettlementAccountsReceivableData | 3 |
| getHbjjlrfpqkqzkjParam | 3 |
| downloadFundValueDetail | 3 |
| getShadowPricingDetailFile | 3 |

## 3) 模块级样例（每模块最多3条）

### xbrl-financeindex

| param_code | method_name | class_name | location_type | file_path | line |
|---|---|---|---|---|---:|
| BU_REP_XBRL_30TNSFBHNHGJYFY | avgRemainingMaturityDetail | DatasetFunc | enum_call | xbrl-financeindex/xbrl-financeindex-service/src/main/java/com/hundsun/xbrl/financeindex/funclib/DatasetFunc.java | 8862 |
| BU_REP_XBRL_30TNSFBHNHGJYFY | avgRemainingMaturityFlowDetail | DatasetFunc | enum_call | xbrl-financeindex/xbrl-financeindex-service/src/main/java/com/hundsun/xbrl/financeindex/funclib/DatasetFunc.java | 9057 |
| BU_REP_XBRL_30TNSFBHQSBFJ | avgRemainingMaturityDetail | DatasetFunc | enum_call | xbrl-financeindex/xbrl-financeindex-service/src/main/java/com/hundsun/xbrl/financeindex/funclib/DatasetFunc.java | 8860 |

### xbrl-xbrl

| param_code | method_name | class_name | location_type | file_path | line |
|---|---|---|---|---|---:|
| BU_REP_XBRL_AHYFLGPSFTJWC | ahyflgpsftjwc | CalculateServiceImpl | enum_call | xbrl-xbrl/xbrl-xbrl-service/src/main/java/com/hundsun/xbrl/xbrl/service/impl/CalculateServiceImpl.java | 2062 |
| BU_REP_XBRL_BGQNZQHGRZYERQLX | getBondRepurchaseDetailFile | InstancebaseServiceImpl | direct_call | xbrl-xbrl/xbrl-xbrl-service/src/main/java/com/hundsun/xbrl/xbrl/service/impl/InstancebaseServiceImpl.java | 11103 |
| BU_REP_XBRL_BGQNZQHGRZYESFBHJDM | getBondRepurchaseDetailFile | InstancebaseServiceImpl | enum_call | xbrl-xbrl/xbrl-xbrl-service/src/main/java/com/hundsun/xbrl/xbrl/service/impl/InstancebaseServiceImpl.java | 11107 |

### xbrl-report

| param_code | method_name | class_name | location_type | file_path | line |
|---|---|---|---|---|---:|
| BU_REP_XBRL_LRBSFZSQTTZSY | export | ExcelExportCallable | enum_call | xbrl-report/xbrl-report-service/src/main/java/com/hundsun/xbrl/reportservice/service/impl/preview/ExcelExportCallable.java | 476 |
| SYS_XBRL_GYDCWJMSFHGGMCYZ | getAnnouncementNameMap | InstanceExportServiceImpl | enum_call | xbrl-report/xbrl-report-service/src/main/java/com/hundsun/xbrl/reportservice/service/impl/InstanceExportServiceImpl.java | 1427 |
| SYS_XBRL_PDFMMFS | getPDFNameMethod | InstanceExportServiceImpl | enum_call | xbrl-report/xbrl-report-service/src/main/java/com/hundsun/xbrl/reportservice/service/impl/InstanceExportServiceImpl.java | 1854 |

### xbrl-validate

| param_code | method_name | class_name | location_type | file_path | line |
|---|---|---|---|---|---:|
| BU_REP_XBRL_GLRQXGMJJYJZFQKTJJWQS | zqjjjyjzfqkChecker | ValidateServiceImpl | direct_call | xbrl-validate/xbrl-validate-service/src/main/java/com/hundsun/xbrl/validateservice/service/impl/ValidateServiceImpl.java | 1189 |
| BU_REP_XBRL_GLRQXGMJJYJZFQKTJJWQS | zqjjjyjzfqkChecker | ValidateServiceImpl | direct_call | xbrl-validate/xbrl-validate-service/src/main/java/com/hundsun/xbrl/validateservice/service/impl/ValidateServiceImpl.java | 1189 |

## 4) 归因结论与修复建议

- 主要未匹配来源是**非 @Func 方法**（service/impl、工具方法、衍生明细方法）中直接/枚举读取系统参数。
- 建议在映射阶段增加“方法别名归并 + 调用链上溯”：将 impl 层方法回溯到对应 @Func 入口。
- 对 method_name 为空的记录，优先按 class + line + code_snippet 做二次归属，减少漏匹配。
- 保留 location_type 作为置信度标签：enum_call 通常可直接解析，direct_call 需结合上下文判定。
