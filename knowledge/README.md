# XBRL 全平台业务领域知识库

> 证据驱动；已加深到 **RPC 契约 / 主调用链 / 核心表 / 跨域注入 / 时序图**。日期：2026-11-03。  
> HTML 总览：[`docs/domain-kb/index.html`](../../docs/domain-kb/index.html)

## 推荐阅读路径

**效能 AI / dev-cli / 任务绑流 / FND 节点**（与 XBRL 业务域并列）：  
[`domains/harness-dev-cli-platform.md`](domains/harness-dev-cli-platform.md) — iknow 快速上手指南摘要、本仓短流、MCP、flow 上报、FND-01 契约；操作细节见 `.dev-cli/CLOSED-LOOP.md`。

1. 本 README  
2. [`domains/overview.md`](domains/overview.md) — 先读「同名陷阱」与主链路  
3. [`domains/xbrl-core.md`](domains/xbrl-core.md) — 编排中枢（最深）  
4. validate / finance-index / report-generation / report-submission  
5. [`data-semantics/core-objects.md`](data-semantics/core-objects.md) + [`technical-decisions/layering.md`](technical-decisions/layering.md)  
6. mid-platform / sign-office / web-portal  
7. [`diagrams/`](diagrams/)：上下文图 + **seq-*** 时序图  

## 深度增量

### 第一轮
- XBRL 中枢链、VALIDATE/FINIDX/REPORT/SUBMIT、MID ETL/SysMgmt、对象归属、主时序图

### 第二轮
- [`domains/validate-checkers.md`](domains/validate-checkers.md)：CheckerType 全量 ↔ 实现类、condition、预检 itemCode  
- [`domains/financeindex-runtime.md`](domains/financeindex-runtime.md)：InitMvelMap、CalcApi 分流、通配符顺序  
- [`domains/web-portal.md`](domains/web-portal.md)：views→GSV→后端模块；比对 12 端点；echarts 服务端调用关系  
- 图：`diagrams/gsv-frontend-map.mmd`、`diagrams/checker-dispatch.mmd`

### 第三轮（产品 Documents 吸收）
- [`domains/product-document-kb.md`](domains/product-document-kb.md)：白皮书/手册/需求/设计 → 产品身份、信披 vs 监管报表双轨、FISP、管理人/托管双路径、赢时胜/异构取数、权限与定稿  
- 业务模型侧审核与回写：[`docs/business-model/BM-DOC-AUDIT-2026-11-03.md`](../../docs/business-model/BM-DOC-AUDIT-2026-11-03.md)

### 第四轮（Documents 继续）
- 同文件扩写 §10～16：运行时组件/运维进程、DTL·TA 取数契约、公募 FA/FB/FC 谱系与模板版本截面、商务模块（报送/MOM/REITs）、Word 比对、文字自动化、审计解析  
- mid-platform 补 DOCUMENT_FACT 采集三形态

### 第五轮
- `product-document-kb` §17～20：库表前缀域、INSTANCE VERIFYLOG/LOCKEDLOG、DR3000↔Checker、报告权限四表、非标/CISP/人行/中基协  
- validate-checkers / STAGE-05 同步升级审核对象

### 第六轮
- `product-document-kb` §21～25：CISP 产品穿透（A3024/64/65）、CISP 文件样本、信披看板 HDAP/HBI、参数方案化、20240506 表增量（**FINALLOG**/审计/文字/自动报告）  
- STAGE-05 定稿对象升为库表确认

### 第七轮
- `product-document-kb` §26～29：参数 SYS/BU 全景与计算口径、上游接口目录矩阵、TID staging、TSI 指标平台、`*_ARCH` 技术存档  
- mid-platform / STAGE-06 同步

### 第八轮
- `product-document-kb` §30～33：FISP A 系列接口清单、CISP B 公司系列、人行 299 主题表、估值多版本接口差异矩阵

### 第九轮
- `product-document-kb` §34～37：JiaoYan1～5↔模板映射、7101 元素清单、DTS20250623、人行科目对照同构原则

### 第十轮
- `product-document-kb` §38～41：CISP B 38 张细表、本仓 FISP/人行/CISP/穿透 CODE 覆盖矩阵、FA/YSS 取数分册差
- BM：`STAGE-02` §1.5.1 监管业务面表；`STAGE-06` GAP-B07 更新 + GAP-B08；DOC-AUDIT 监管面评分上调

### 第十一轮
- `product-document-kb` §42～44：CSRC 1～6 ↔ 模板/JiaoYan **错位 +1**（纠正旧「同构编号」说法）；CSRC_1 V2.6；FISP A3012/A1001 与人行 A2000 字段抽样
- `regulatory-baseline-checklist` 补 Documents 侧 CSRC/DTS/JiaoYan 证据指针（**不关闭**现场签批 TODO）

### 第十二轮（停文档深挖 → 签批材料）
- P0 答卷 **DOC/CODE 预填**（不升格 QW）；`QW10-taxonomy-现场签批草案.md`；KB §45
- 入口：`docs/business-model/interviews/`

### 第十三轮
- `P0-建议拍板稿.md`（一键确认）；B3 门禁 CODE：`SYS_XBRL_GMDQBGDGHSCSL` / 净值报后自动已审 / 无全局未审禁报；KB §46

## 目录

| 路径 | 说明 |
|---|---|
| `domains/web-portal.md` | BC-WEB 门户与展现 |
| `domains/report-submission.md` | BC-SUBMIT 报告报送 |
| `domains/xbrl-core.md` | BC-XBRL 核心处理 |
| `domains/report-generation.md` | BC-REPORT 报告生成/导出 |
| `domains/validate.md` | BC-VALIDATE 数据校验 |
| `domains/finance-index.md` | BC-FINIDX 财务指标 |
| `domains/sign-office.md` | BC-SIGN / BC-OFFICE |
| `domains/mid-platform.md` | BC-MID 中台能力 |
| `domains/product-document-kb.md` | **产品文档知识**（Documents 吸收，业务口径） |
| `diagrams/*.mmd` | 系统上下文 / 模块地图 / 主数据流 / 领域图 |

## 事实标记

- `CODE_FACT`：代码或构建文件直接支持
- `DOCUMENT_FACT`：模块 CLAUDE/README/正式 docs
- `INFERENCE`：多证据推导
- `待确认`：证据不足

## 待确认汇总（首版）

1. `xbrl-compare` / `xbrl-transfer` 的 `build.gradle` **未**声明依赖 `xbrl-common`，与 MIDAREA CLAUDE「典型依赖 common」表述不一致 — 以代码为准。
2. `xbrl-reportsubmission` 使用 Hutool SOAP，本仓 **未** Gradle 依赖 `xbrl-webservice` 桩 — 运行时契约关系待确认。
3. `xbrl-office`（Python:12311）在 FUNCAREA 内无调用方证据；与 BUSAREA 报告 Word 能力边界待确认。
4. `xbrl-smooth-tool` 与 `xbrl-datamigration` 的迁移职责边界待确认。
5. `xbrl-report` 是否直查实例表 vs 仅 RPC — 未逐条核验。
6. Apollo 模板工程（`xbrl-apollo`）与运行时配置中心耦合方式未核。

## 非目标

实现级类/字段清单、生产部署实测、ARC 正式工作流状态回填 — 均不在本知识库首版范围。
