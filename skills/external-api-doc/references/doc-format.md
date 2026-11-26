# 文档格式规范

本文件描述对外接口文档的版式与 spec 结构。只讲格式，不含任何业务内容。

## 章节骨架

| 顺序 | 章节 | 必填 | spec 键 |
| --- | --- | --- | --- |
| 封面 | 公司名 / 文档标题 / 部门 / 年月 | 是 | `meta` |
| — | 文档属性表 | 是 | `meta` |
| — | 文档变更历史清单 | 是 | `history` |
| — | 版权说明 | 是 | 固定文案，无需配 |
| — | 目录 | 是 | 固定字段 `TOC \o "1-3"` |
| 1 | 引言 | 是 | `background` `glossary` `readers` |
| 1.1 | 业务背景和需求概述 | 是 | `background` |
| 1.2 | 名词解释 | 是 | `glossary` |
| 1.3 | 读者 | 是 | `readers` |
| 2 | 方案概述 | 是 | — |
| 2.1 | 业务流程 | 是 | `flow` `flow_note` |
| 2.2 | 数据字典 | 否 | `dictionary_intro` `dictionaries` |
| 2.3 | 新增标准数据类型 | 是 | `new_datatypes`，无则写「无。」 |
| 2.4 | 新增标准字段 | 是 | `new_fields`，无则写「无。」 |
| 2.5 | 业务模型 | 是 | `model` |
| 2.6 | 逻辑设计 | 是 | `logic` |
| 2.6.1 | 处理逻辑 | 是 | `logic.steps` `logic.emphasis` |
| 2.6.2 | 字段赋值规则 | 是 | `logic.field_mapping` |
| 2.6.3 | 校验规则 | 是 | `logic.validation` |
| 2.6.4 | 幂等与重复调用 | 是 | `logic.idempotent` |
| 3 | 接口定义 | 是 | `api` |
| 3.1 | 入参字段定义 | 是 | `api.params` `api.sub_params` |
| 3.2 | 出参字段定义 | 是 | `api.common_fields` `api.result_fields` |
| 3.2.1 | 通用字段 | 是 | `api.common_fields` |
| 3.2.2 | `<类名>` 类定义 | 是 | `api.result_class` `api.result_fields` |
| 3.2.3 | 返回示例 | 否 | `api.response_examples` |

## 表格约定

- 每张表用一个 dict：`{"rows": [[...], ...], "widths": [...]}`；`widths` 省略时按列数取默认值。
- `rows[0]` 固定是表头，自动加底色（`D9E2F3`）并设为跨页重复。
- 单元格文本里的换行用 `\n`，会拆成多个段落 —— 错误码、多值备注用它，不要挤成一行。
- `widths` 单位为 dxa，总和必须等于 9026（A4 减左右各 1 英寸页边距）。

各表头（按出现顺序）：

| spec 键 | 列 |
| --- | --- |
| `history` | 文档版本号 / 变更日期 / 修改人 / 描述 |
| `glossary` | 名词 / 说明 |
| `dictionaries` | 字典编号 / 字典名称 / 取值 / 取值含义 |
| `model.fields` | 字段名 / 字段名称 / 类型 / 是否可空 / 说明 |
| `logic.field_mapping` | 字段 / 赋值规则 |
| `api.params`、`api.sub_params` | 参数名 / 类型 / 描述 / 是否必填 |
| `api.common_fields`、`api.result_fields` | 字段代码 / 字段名称 / 字段类型 / 备注 |

## 版式参数（生成器内置，一般不用改）

- 页面 A4（11906 × 16838 dxa），上下左右页边距 1440 dxa，页脚居中页码。
- 正文宋体 / Times New Roman 五号（sz=21，半磅），行距 1.33。
- 标题黑体，H1 14pt、H2 12pt、H3 10.5pt。
- 报文与 JSON 块用 Consolas 9pt、左缩进 360 dxa、段前段后 0。
- `word/settings.xml` 里开了 `updateFields`，Word 打开时目录域会自动刷新。

## 通用部分从哪来

header 鉴权格式（`Isms6-Token` / `Isms6-Encrypt`）与错误码体系（`returnCode` 100/101、
`errorCode` 101000 系列）来自现有外部接口实现，属通用约定，可直接沿用。
但**业务背景、名词解释、表格内容必须由本次接口自身推出**，不得从其他接口文档搬运。
