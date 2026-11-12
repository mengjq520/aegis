# BC-VALIDATE：Checker / 预检全量（深度附录）

> 源码根：`XBRL-BUSAREA/xbrl-validate/xbrl-validate-service`  
> 主枚举：`enums/CheckerType.java` · 工厂：`checker/CheckerFactory.java`

## 1. 分发机制（CODE_FACT）

```text
Spring 收集全部 IChecker Bean → checkerMap
getChecker(type):
  for checker in checkerMap:
    if checker.existsChecker(type):
      return checker.getClass().newInstance()  // 每次新实例
  return null
```

`ValidateServiceImpl` 对规则 `engineFunc` 调 `CheckerType.getCheckTypeByCode` 后取 Checker。  
特殊：`TEXT_VALIDATE` 展开为 `TEXT_VALIDATE1/2/3`；`JZ_JYQ`/`QT_JYQ` 无独立 Checker（服务内专项/汇总）。

## 2. 主校验 CheckerType → 实现类

| code | 含义 | 实现类 |
|---|---|---|
| `FK_JYQ` | 必填 | `RequiredChecker` |
| `TABLE_REMARK` | 表无值时备注非空 | `TableRemarkChecker` |
| `CONSISTENT_CUSTODIAN_DATA` | 托管人信息一致性 | `ConsistentCustodianDataChecker` |
| `ARTICULATE` | 勾稽 | `ArticulateChecker` |
| `GRADINGSUM` | 总=分级之和 | `GradingsumChecker` |
| `ARTICULATION` | 元素间运算 | `ArticulationChecker` |
| `FUNCTIONAL` | 函数运算 | `FunctionalChecker` |
| `ANNUAL_EQUALS_4_QUARTER` | 年报=四季度 | `AnnualEqualsFourthQuarterChecker` |
| `SEMIANNUAL_EQUALS_2_QUARTER` | 中报=二季度 | `SemiannualEqualsSecondQuarterChecker` |
| `SEMIANNUAL_EQUALS_12_QUARTER` | 中报=一二季之和 | `SemiannualEqualsFirstSecondQuarterChecker` |
| `ANNUAL_EQUALS_QUARTER` | 年报=四季之和 | `AnnualEqualsQuarterChecker` |
| `EQUALS_LYP_SEMIANNUAL_TP` | 本期上期=上期中报本期 | `EqualsLypSemiannualTpChecker` |
| `EQUALS_LYP_ANNUAL_TP` | 本期上期=上期年报本期 | `EqualsLypAnnualTpChecker` |
| `TP_EQUALS_LYP_TP` | 本期=上期本期 | `TpEqualsLypTpChecker` |
| `RANGE` / `LENGTH` / `DICTIONARY` / `NUMBER` | 范围/长度/字典/数字 | `RangeChecker` / `LengthChecker` / `DictionaryChecker` / `NumChecker` |
| `NOTEXIST` / `EXCEPTNOTEXIST` / `GRADINGNOTEXIST` | 不存在类 | `NotExistChecker` / `ExceptNotExistChecker` / `GradingNotExistChecker` |
| `SAME_TIME_EXIST` | 不可同时存在 | `SameTimeExistChecker` |
| `CUSTOM_VALIDATOR` | 自定义（可调 TextAutomateCalcApi） | `CustomValidatorChecker` |
| `UNEQUAL` | 变更前后不能一致 | `UnequalChecker` |
| `TEXT_VALIDATE1/2/3` | 空格/百分号/连续标点 | `TextValidateChecker1/2/3` |
| `SYNTAX_CHECK` | 语法语义（可接大模型开关） | `SyntaxChecker` |
| `JZ_JYQ` / `QT_JYQ` / `TEXT_VALIDATE` / `ELEMENTPID` | 无专用 IChecker | 见上说明 |
| `MvelChecker` | 存在但 `existsChecker` 未覆盖 | **不会**被工厂选中 |

## 3. 前置条件 Checker（condition/）

| code | 类 | 要点 |
|---|---|---|
| `JJLB` | `FundNetChecker` | 基金类别 元素 0010 |
| `PDSX`/`SJSX`/`SFFJ` | `FrequentChecker`/`IsTimeChecker`/`IsGradedChecker` | 1755/1754/1756 |
| `SFZX`/`SFETF`/`SFZPJJJL`/`SFJPJJJL` | 转型/ETF/增解聘经理 | 2622/2624/2847/2848 |
| `SFJCQ`/`SFSJ`/`SFZSJJ`/`SFMOM`/`SFFOF` | 建仓/审计/指数/MOM/FOF | 3538/2553/2625/3583/3343 |
| `FBQJJRKSRQSFYZ` | `ClosureChecker` | 封闭期日期有值 |
| `SFBGQNCL`/`SFQNNTQNCL` | 报告期/去年同期成立 | `ReportingPeriodChecker` / `LastYearPeriodChecker` |
| `SFTYCBFZJ` | 摊余成本法债基 | 6798 |
| `SFLRFP`/`SFZXCLJJ`/`SFJGHFJ`/`SFQDII` | 利润分配/中性策略/结构化/QD | 对应 *Checker |
| `ZDYQZTJ` | `ZdyqztjChecker` | MVEL 自定义前置 |
| `FUNDID`/`ISLAUNCHEDFUND`/`SFBGQNPTZFJ` | 产品/发起式/普通转分级 | 对应 Checker |
| `ELEMENTPID` | 无 Checker | `CheckerCollecter` 过滤 |

## 4. DataReader

仅 `DataReaderType.XBRL` → `XbrlDataReader`（`DataReaderFactory`）。

## 5. 预检 PreInspectionNumber（节选映射）

`PreCheckServiceImpl.checkResult` 按 itemCode switch，约 42 项。代表：

| code | 处理 |
|---|---|
| 1001–1002 | 数据源配置/连通 |
| 1003–1006/1015–1016 | 估值/券余额/凭证/净值季度与年度 |
| 1007–1014 | 元素方案、回购、流水、登记日估值、质押、科目余额等 |
| 1017–1019 | 行业分类、估值与券余额一致性 |
| 1024–1032 | 登记日/两季系列检查、FOF 缺证券比率 |
| 1102–1114 | 产品辅助信息、分级、基准、未锁定列表等 |
| 1201–1202 | 托管/管理人代码 |
| 1301–1304 | 指标数据源、交易日历、权限、自定义指标 |
| 9901 | 模块 License |

完整 des 见 `enums/PreInspectionNumber.java`。

## 6. 证据与缺口

- 证据：上述枚举/工厂/condition 包/PreCheckServiceImpl  
- 缺口：规则表样例与 CheckerType 的生产配置分布未统计；`CheckTypeEnum`（结果展示）≠ 完整 `CheckerType` 映射

## 附录：产品文档 DR3000 ↔ CheckerType（DOCUMENT_FACT + INFERENCE）

库表设计字典 **DR3000** 仅 7 类产品分类；实现 CheckerType 为扩展集。粗映射见 [`product-document-kb.md`](product-document-kb.md) §17.4。  

监管文层全套见 [`product-document-kb.md`](product-document-kb.md) **§34**：JiaoYan1 净值 / 2 季报 / 3 年中报(+REITs 第二部分) / 4 临公 / 5 概要；与模板第 1～5 号、CSRC 技术指引同构。勾稽类规则主要落入 `ARTICULATE`/`GRADINGSUM` 等，必填落入 `FK_JYQ`。  

持久化：设计分册 `Txbrl_Check_*` 与运行时 `TSC_CHECK_*` 并存关系待 CODE 确认。
