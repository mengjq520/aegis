# BC-WEB：门户与前端 GSV 映射（深度版）

## 1. 边界与职责 / 不负责

**职责**：主门户 UI、比对独立壳、浏览器内 ECharts；经 REST 调各后端 GSV。  
**不负责**：业务规则；服务端 SVG 渲染由 `xbrl-echarts` 供 **report** 调用，前端不直接依赖该包。

## 2. 应用结构

| 应用 | 路径 | 角色 |
|---|---|---|
| xbrl-web | `XBRL-WEB/xbrl-web` | 主信披前端；`publicPath:/xbrl/`；HUI `autoRouting` |
| xbrl-web-moduleapp | `XBRL-WEB/xbrl-web-moduleapp` | 「信息披露比对系统」壳；SEE `xbrl7` |
| xbrl-echarts | `XBRL-WEB/xbrl-echarts` | Node `POST /render-svg`；被 report 服务端调用 |

菜单：`getUserAuthMenus`（systemmanagement）动态注册，非静态全量 router 表。

## 3. 协议（CODE_FACT）

```text
POST {PREURL_PROTECT}/xbrl/{GSV服务名}/v/{方法名}
```

封装：`src/common/api/api.js`（axios）+ `src/api/**`；大量页面在 `*.vue` 内联 URL。

## 4. views 一级模块 → 后端域

| views 目录 | 业务 | 主要 GSV |
|---|---|---|
| `reportmanagement` / `instancebase` | 报告/实例生命周期 | `xbrl` + `reportservice` |
| `verifyandsign` | 验签/签章 | `xbrl`（instanceCheck/signXml 等） |
| `checkplatform` / `reportVerify` | 校验平台/核对 | `xbrl-validate` |
| `datainterface` | ETL | `etl` |
| `basicdata` / `basicset` | 基础数据/设置 | `systemmanagement` |
| `financeindex` | 指标/数据集 | `financeindex` |
| `submissionManage` / `automatedReportingPlatform` | 报送/自动报送 UI | 多走 `xbrl`（Submitted*） |
| `home` | 工作台聚合 | xbrl / validate / etl / systemmanagement |

## 5. 抽样方法 → 后端（CODE_FACT）

| 前端能力 | URL 片段 | 后端模块 |
|---|---|---|
| 实例页/保存/计算 | `/xbrl/xbrl/v/{getInstancebasePage,saveInstancebase,calculate,…}` | xbrl-xbrl |
| 一键报送（UI） | `/xbrl/xbrl/v/oneKeySubmit` | **先到 XBRL SubmittedApi**，再 RPC SubmitApi |
| 预览/导出 | `/xbrl/reportservice/v/{previewHtm,wordExport,pdfExport,…}` | xbrl-report |
| 校验/预检 | `/xbrl/xbrl-validate/v/{validateReportList,checkResult,…}` | xbrl-validate |
| ETL | `/xbrl/etl/v/{listEtlJob,manualExe,etlMonitorMainLog,…}` | xbrl-etl |
| 产品树/参数 | `/xbrl/systemmanagement/v/{selectFundTree,getSystemParamValueByParamCode,…}` | systemmanagement |
| 指标 | `/xbrl/financeindex/v/{getDataSetTree,saveDataSet,…}` | financeindex |

**INFERENCE 服务名**：`xbrl-lcc`、`xbrl-sh`（本仓无对应目录，属环境/客户化 GSV）。

## 6. 比对前端（moduleapp）

前缀 `/xbrl/compare/v/` → `XBRL-MIDAREA/xbrl-compare`：

`upload`、`getXbrlCompareProgress/Result`、`get/post/put/delete XbrlCompareTransform|Index`、`getXbrlCompareScheme` 等。  
主站 xbrl-web **无** compare 路径引用（CODE_FACT）。

## 7. 与 echarts

- 前端：npm `echarts` 客户端图  
- 服务端出图：`xbrl-report` RestTemplate → `xbrl-echarts:/render-svg`（Java 侧证据，非前端）

## 8. 证据与待确认

**证据**：`hui.config.js` proxy、`api.js`、`src/api/**`、`views/**`、moduleapp `xbrlcompareconfig.js`。  
**待确认**：全量 `/xbrl/*/v/*` 去重清单（约 2000+ 引用）；菜单 URL 与 GSV 的运营配置表。
