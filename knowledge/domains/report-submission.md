# BC-SUBMIT：报告报送（深度版）

## 1. 边界与职责 / 不负责

**职责**：证联网/协会 SOAP 报送与校验测试、PDF/日报拉取；XB3/天弘/直连/FA3 等扩展入口。  
**不负责**：实例打包前的业务编排（在 BC-XBRL `SubmittedServiceImpl`）；本地 PKCS7 签章主体（BC-SIGN）。

## 2. 核心业务对象与术语

| 对象 | 说明 |
|---|---|
| `SubmitApi` | 唯一 RPC 契约（6 方法） |
| `SubmitUtil` | Hutool `SoapClient` 封装 |
| `SubmitResultVo` | SOAP 响应解析结果 |
| 扩展服务 | `SubmitForXb3ServiceImpl`、`ReportForThfundServiceImpl`、`DirectServiceImpl`、`XbrlInstanceDetailForFa3ServiceImpl` |

**无本地 MyBatis 主库**；依赖入参文件路径 + 外部 SOAP/JDBC。

## 3. 关键业务能力与用例链路

### 3.1 RPC（CODE_FACT）

`SubmitApi`：`serverConnectTest`、`oneKeySubmit`、`getDailyReport`、`getReportPDF`、`validateTest`、`validateTestUpgrade`。

### 3.2 主用例：一键报送

```text
SubmitController.oneKeySubmit
  → SubmitServiceImpl.oneKeySubmit（分布式锁 xbrlSendToAmac_oneKeySubmit）
  → 读 PDF/XBRL 文件字节
  → 按 MethodName 分支
  → SubmitUtil.upload / uploadPDF / validateTest / …
  → SoapClient.create(endPoint).send()
  → 解析 XML/JSON → SubmitResultVo
```

上游（BC-XBRL）：

```text
SubmittedServiceImpl.oneKeySubmit
  → 配置/实例校验 → reportingFilePackaging
  → SubmitApi.oneKeySubmit
  → addSubmittedReturnlog → updateInstanceSubmitState
```

### 3.3 SOAP 操作扩展点（SubmitUtil）

`upload`、`uploadPDF`、`uploadPDFCorrect`、`uploadXBRLCorrect`、`validateTest`、`validateTestUpgrade`、`getReportPDF`、`getDailyReport` 等；与 `xbrl-webservice` WSDL 操作名对齐但 **未** Gradle 依赖该桩。

`validateTestUpgrade` 路径含国密 `Sm2Utils`/`Sm3Utils`（协会侧签名校验场景）。

### 3.4 并行 HTTP 入口（非 SubmitApi）

`SubmitForXb3Controller`、`SmDirectFileHttpController`、`ReportForThfundController`、`XbrlInstanceDetailForFa3Controller`；直连 URL 预加载 `DirectFilePreLoad`。

## 4. 当前承载模块

`xbrl-reportsubmission-api` / `-service`（`SubmitApplication`，排除 DataSourceAutoConfiguration）/ `-servlet`。  
依赖：`xbrl-common`、`xbrl-dependency-starter`；**无** `@CloudReference`。

## 5. 对外协作

| 方向 | 对方 | 方式 |
|---|---|---|
| 被 CALLS | BC-XBRL / 部分 validate 依赖面 | `SubmitApi` |
| CALLS | 监管 SOAP | Hutool |
| JDBC（扩展） | FA3/xbrl3 库 | `Fa3DbUtil` 查询 `txbrl_instancebase` 等 |
| 旁证 | `xbrl-webservice` | WSDL，未连 Gradle |

## 6. 证据与待确认

**证据**：`SubmitApi`、`SubmitServiceImpl`、`SubmitUtil`、上游 `SubmittedServiceImpl`。  
**待确认**：JAR vs WAR；是否废弃 webservice 桩；生产 endpoint 配置来源（仅记机制，不记密钥）。
