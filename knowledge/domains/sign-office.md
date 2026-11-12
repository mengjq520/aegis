# BC-SIGN / BC-OFFICE（深度版）

## A. BC-SIGN

### 职责

XBRL 数字签名 / 验签 / 证书库；被 `xbrl-xbrl` 等经 `SignApi` 调用。

### RPC（CODE_FACT）

`SignApi`：`sign`、`signFile`、`signAndZip`、`validate`。

### 主链路

```text
SignApi.sign(bytes)
  → SignController → SignServiceImpl.sign
  → XbrlSigner.getPrivateKey（txbrl_cer_base + 本地密钥材料）
  → SignUtils 生成 PKCS7 签名串
```

验签路径使用 Batavia `XbrlProcessor`。证书：`CerBaseController` / `CerBaseWebService` / `CerBaseMapper` → 表 `txbrl_cer_base`。

### 依赖

`xbrl-common`、`xbrl-dependency-starter`、Batavia；**无** BUSAREA `@CloudReference`。  
与报送侧 `validateTestUpgrade`（协会远程验签）是不同通道。

---

## B. BC-OFFICE

### 职责

Python Flask：`/word/updatetoc`、`/word/docx2doc`、`/pdf/exportPdf`；入口 `xbrlOfficeService.py:12311`。

### 主链路

上传 → `wordController` → `wordService`/`toc`/`wps`（线程锁+临时目录）→ 回传文件。

### 协作

FUNCAREA 内无调用方证据；报告域使用 Aspose/`MsOfficeApi`。**待确认**谁调用 Office 服务及与 report preview 边界。
