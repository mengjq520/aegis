---
name: dataset-method-analyzer
type: skill
description: 分析 @Func 注解的 Java 数据集方法，提取系统参数并生成方法-参数映射表。触发：XBRL 指标集分析、BU_REP_XBRL 参数、指标集与参数对应关系。
version: 0.1.0
status: draft
targets: [claude]
triggers:
  - 数据集方法
  - dataset-method-analyzer
  - @Func
  - 指标集
  - XBRL 参数
tags: [xbrl, java, legacy]
updated: 2026-05-31
---
# 数据集方法分析器

## AI 执行指令

**禁止**：使用 Read 工具读取 `scripts/` 目录下的任何 `.py` 文件。
**允许**：使用 Shell 工具直接执行 `python xxx.py` 命令。

原因：脚本仅在本地执行，读取源码会浪费 token。下方摘要已包含所有必要信息。
例外：仅当用户明确要求「修改脚本」或「查看脚本源码」时才读取。

## 快速执行

```bash
python scripts/extract_method_names.py           # 输出: method_names.json
python scripts/query_param_codes.py              # 输出: param_code_prefixes.txt
python scripts/extraction_params.py              # 输出: extracted_params.json
python scripts/generate_method_param_mapping.py  # 输出: method_param_mapping.md
python scripts/generate_sql.py                   # 输出: mapping.sql
```


## 脚本摘要

| 脚本 | 输入            | 输出 | 关键逻辑 |
|------|---------------|------|----------|
| `extract_method_names.py` | Java源码目录      | `method_names.json` | 正则匹配 `@Func` 注解 |
| `query_param_codes.py` | MySQL      | `param_code_prefixes.txt` | 查询 `TSYS_PARAMETER` 表 |
| `extraction_params.py` | Java源码 + 前缀文件 | `extracted_params.json` | 匹配 `getParams()` 调用 |
| `generate_method_param_mapping.py` | 上述 JSON 文件    | `method_param_mapping.md` | 合并生成映射表 |
| `generate_sql.py` | `method_param_mapping.md` | `mapping.sql` | 生成 SQL INSERT 语句 |
| `query_decode_indexno.py` | MySQL     | 控制台输出 | 查询指标编号解码 |

## 输出示例

`method_param_mapping.md` 格式：

| 指标集（indexno_id） | 方法名称 | 参数代码 |
|---------------------|---------|----------|
| 1539, 1540, 1541 | avgRemainingMaturityRatioOfPortfolio | BU_REP_XBRL_30TNSFBHQSBFJ |

## 依赖安装

```bash
pip install -r scripts/requirements.txt
```
