# BC-REPORT：报告生成 / 导出（深度版）

## 1. 边界与职责 / 不负责

**职责**：基于实例与模板做 HTML/Word/PDF/Excel 预览与导出、图表、归档、异步进度；`MsOfficeApi` 调 Office。  
**不负责**：实例创建/计算编排、规则校验引擎、监管 SOAP。

## 2. 核心业务对象与术语

| 对象 | 说明 |
|---|---|
| 导出总线 | `InstanceExportServiceImpl` |
| 预览内核 | `WordPreviewCallable` / `BasePreview` / `ShowChapter` / `HtmlChart` |
| 导出任务 | `PdfExportCallable` / `ExcelExportCallable` + `ProcessFutureTaskServiceImpl` |
| 读库 | 直接读 `TXBRL_INSTANCEBASE`/`DETAIL`/`TEMPLATE_*`/`ELEMENT_INFO` 等（**无**依赖 `xbrl-xbrl-api`） |

## 3. 关键业务能力与用例链路

### 3.1 RPC（仅 3 个 Api，CODE_FACT）

**`InstancebaseApi`（reportservice）**：`previewHtm`、`wordExport`/`wordDocExport`、`excelExport`/`singleExcelExport`、`pdfExport`/`pdfExportAsync`、`financialReportExport`、`fileArchive`、`getChart*`、`getReportFiles`/`getReportPdfFiles`、`validateNumericElements`、`getTemplateImportSwitch` 等。

**`ReportConfigApi.getPropValue`** · **`MsOfficeApi.invokeMsOffice`**

注意：与 BC-XBRL 的 `InstancebaseApi` **同名不同模块**；xbrl-xbrl 通过 `@CloudReference` 引用 **reportservice** 包下的该 Api。

### 3.2 主用例：HTML 预览

```text
InstancebaseController.previewHtm
  → InstanceExportServiceImpl.previewHtm（InstancebaseAtom.getInstancebase）
  → WordPreviewCallable.preview
  → buildReportData → getHtml（TemplateService + BasePreview.templateMap）
  → splitPreviewHtml / multiSplitHtml / processHtml
  → ShowChapter.isShowChapter 等后处理 → Base64 返回
```

### 3.3 扩展点

- `preview/`：`HtmlDyncTable`、`ShowSpecial`、`Xbrl3WordHandle`
- 异步导出 + `ProgressBarApi`
- Aspose / `MsOfficeUtils`
- 归档 `FileArchiveImpl`
- xbrl3：`domain.xbrl3` / `TXBRL3_*`

## 4. 当前承载模块

`xbrl-report-api` / `xbrl-report-service`（`ReportserviceApplication`）/ servlet。  
依赖：`xbrl-report-api`、`xbrl-excel`、`xbrl-systemmanagement-api`。

## 5. 对外协作

**注入**：`FundAssistApi`、`FundInfoApi`、`ManagersApi`、`SystemParamApi`、`ProgressBarApi`、`OmcAdapterApi`、`TxbrlRichTextElementApi`。  
**被依赖**：`xbrl-xbrl` → `ReportConfigApi` / `MsOfficeApi` / reportservice.`InstancebaseApi`。

**关键表**：`TXBRL_INSTANCEBASE`、`TXBRL_INSTANCE_DETAIL`、`TXBRL_TEMPLATE_INFO`、`TXBRL_TEMPLATE_CATALOG_MAP`、`TXBRL_CATALOG_INFO`、`TXBRL_ELEMENT_INFO`、`TXBRL_INSTANCE_JJFJXX`、`TB_FUND_INFO`。

## 6. 证据与待确认

**证据**：三 Api；`InstanceExportServiceImpl`；`preview/*`；Gradle 无 `xbrl-xbrl-api`。  
**待确认**：共享库直读实例表的一致性/权限边界；与 `xbrl-office`、本域 Aspose 的调用分工。
