---
name: external-api-doc
type: skill
description: >
  把业务侧提供的表结构、接口逻辑与出入参，产出为公司统一格式的对外接口文档（docx）。
  触发：生成接口文档、对外接口文档、输出接口文档、接口文档格式、external-api-doc。
version: 0.1.0
status: draft
responsibility: 把业务侧提供的表结构、接口逻辑与出入参产出为符合公司模板的对外接口文档
targets: [claude]
tier: optional
risk: low
triggers:
  - 生成接口文档
  - 对外接口文档
  - 输出接口文档
  - 接口文档格式
  - external-api-doc
dependencies:
  mcp: []
  scripts:
    - scripts/gen_api_doc.py
inputs:
  - name: table_name
    required: true
    description: 业务表名（如 TB_IndexElem）；字段清单从 isms6-ares 元数据取，用户直接给出时以其为准
  - name: write_logic
    required: true
    description: 接口写入逻辑，如新增 / 先删后插 / 覆盖维度 / 事务边界 / 幂等语义
  - name: api_contract
    required: true
    description: 接口地址、请求方式、header 约定、入参与出参字段
  - name: output_path
    required: false
    description: 输出 docx 路径；缺省按客户目录归档
outputs:
  - name: spec_json
    format: json
    description: 文档规格文件，填好后作为生成器输入，可复用于同表文档的参数微调
  - name: docx
    format: file
    description: 对外接口文档，含封面、文档属性、变更历史、版权说明、目录与三大章节
boundaries:
  - 只产出文档；不写业务代码、不改表结构、不产出 SQL
  - 不臆造业务背景；参考文档只借版式与通用部分，不搬运其业务内容
  - 表字段类型无法从元数据推导时必须标记未知并停下，禁止凭印象补
  - 出入参的必填性、格式、默认值未经用户确认不得落笔
  - 覆盖已存在的 docx 前必须先确认；目标被占用时报 DOCX_LOCKED 并停
failure_codes:
  - code: SPEC_INCOMPLETE
    meaning: spec 缺少必填键，生成器拒绝执行
  - code: DOCX_LOCKED
    meaning: 目标 docx 被 Word 等进程占用，无法写入
  - code: STRUCTURE_ERROR
    meaning: 产出文档 XML 不良构、关系部件缺失或部件未被 Content_Types 覆盖
  - code: FIELD_TYPE_UNKNOWN
    meaning: 无法从 ares 元数据推导字段类型或长度
  - code: PARAM_UNCONFIRMED
    meaning: 出入参必填性/格式/默认值未获用户确认
  - code: SOURCE_MISSING
    meaning: 用户指定的表在 isms6-ares 中找不到定义
gates:
  - 出入参与写入逻辑经用户确认后才进入生成
  - 表字段以 isms6-ares 元数据为唯一来源，取不到即停
  - 生成后必须通过生成器内建结构自检（check_docx 零问题）才算完成
tags: [doc, api, contract, optional]
updated: 2026-09-14
---

# 对外接口文档生成

把「表结构 + 接口逻辑 + 出入参」三份输入，产出为公司统一格式的对外接口文档（.docx）。
生成器零第三方依赖，只写文档，不碰代码、SQL 与表结构。

## 何时执行

- 用户要求「生成/输出接口文档」「按 XX 格式写对外接口文档」。
- 新对外接口设计定稿，需要交付给客户或联调方。

不适用：内部接口说明、表结构变更单、需求/任务单（这些走各自入口）。

## 执行步骤

### 1. 收集三份输入

| 输入 | 来源 | 缺省处理 |
| --- | --- | --- |
| 表结构 | `isms6-ares` 元数据，路径见 `references/collect-table-fields.md` | 取不到 → `SOURCE_MISSING`，停下问用户 |
| 写入逻辑 | 用户口述 / 设计稿 | 必须先复述确认 |
| 出入参 | 用户口述 / 现有代码 | 必须先确认 |

读取元数据的具体路径与编码陷阱见 `references/collect-table-fields.md`。

### 2. 确认出入参（强制闸门）

生成前必须把下面几项逐条与用户确认，未确认不得进入第 3 步：

1. 接口地址与归属客户/系统；
2. 入参字段名（驼峰还是下划线）、类型、必填性；
3. 日期类字段的格式与「无值」时的取值；
4. 由系统生成还是由调用方传入的字段（如更新时间、数据来源）；
5. 写入逻辑的删除范围与覆盖维度；
6. 校验强度（只校必填，还是查库校验存在性）与条数上限；
7. 出参结构。

拿不准就用选项化提问，不要自行拍板后写进文档。

### 3. 填 spec

复制 `scripts/spec.example.json`，按同一结构填。必填顶层键：
`meta` `history` `background` `glossary` `flow` `dictionaries` `model` `logic` `api`。
各键含义与表格宽度规则见 `references/doc-format.md`。

### 4. 生成

```bash
python3 skills/external-api-doc/scripts/gen_api_doc.py <spec.json> <out.docx>
```

生成器写完会跑内建结构自检（XML 良构、rId 可解析、Content_Types 覆盖）。退出码：

| 退出码 | 含义 |
| --- | --- |
| 0 | 成功 |
| 2 | `SPEC_INCOMPLETE`，缺少必填键 |
| 3 | `DOCX_LOCKED`，目标被 Word 占用 |
| 4 | `STRUCTURE_ERROR`，产出文档结构不合格 |

### 5. 交付前自检

- 文档里出现的每个字段名，能在 `isms6-ares` 元数据中对上；对不上的必须标未知。
- 背景段只能由本次接口自身推出；不得引用其他文档的业务内容。
- 目录为 Word 域，告知用户打开后 `Ctrl+A` → `F9` 生成页码。
