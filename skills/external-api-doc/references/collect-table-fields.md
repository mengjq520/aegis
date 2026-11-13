# 从 isms6-ares 取表结构与字段类型

写接口文档前，`2.5 业务模型` 那张表的字段名、中文名、类型、可空性必须来自元数据，不能凭印象。

## 取数路径

仓库：`../isms6-ares`（与 isms6-system 同级）。

| 要什么 | 从哪取 |
| --- | --- |
| 表有哪些字段、哪些非空、唯一索引是什么 | `Base/database/**/TB_XXX.table` |
| 每个字段的中文名与业务数据类型 | `元数据/metadata/stdfield.stdfield` |
| 业务数据类型对应的长度与底层类型 | `元数据/metadata/datatype.datatype` |
| 字段中文注释 | `数据字典脚本/_<模块>_ORTableComment.sql` |
| 字典取值 | `元数据/metadata/dict.dict` |

`.table` 文件只给字段名与 `nullable`，类型要经 `stdfield` → `datatype` 两跳推导：

```
.table 里的 fieldName
  -> stdfield.stdfield 的 name 属性,取 dataType（如 HsSecurityCode）
  -> datatype.datatype 的 name 属性,取 length / precision
     HsSecurityCode = STDstr  -> VARCHAR2(32)
     HsDate         = STDdate -> NUMBER(8)
     HsDateTime     = STDdatetime -> NUMBER(14,6)
     HsNType        = STDtinyInt -> NUMBER(2)
     HsChar64       = STDstr  -> VARCHAR2(64)
```

## 编码陷阱

`元数据/metadata/*.dict` 与 `数据字典脚本/*.sql`（含 `_ORTableComment.sql`）是 **GBK**。
直接按 UTF-8 读会乱码或抛 `UnicodeDecodeError`，按 GBK 读再输出到 UTF-8 终端同样显示为乱码，
但那只是终端编码问题，写进文档的内容是对的。取数时显式指定编码：

```python
open(path, encoding="gbk", errors="ignore")
```

`.table`、`stdfield.stdfield`、`datatype.datatype` 是 UTF-8。

## 取数示例

```bash
# 1. 表在哪个目录
grep -ril "TB_IndexElem" ../isms6-ares/Base/database/

# 2. 字段清单与非空约束
cat ../isms6-ares/Base/database/index/TB_IndexElem.table

# 3. 字段中文名与业务类型
grep -n "name=\"index_scode\" " ../isms6-ares/元数据/metadata/stdfield.stdfield

# 4. 中文注释（GBK）
python -c "
d = open(r'../isms6-ares/数据字典脚本/_index_ORTableComment.sql', encoding='gbk', errors='ignore').read()
print([l for l in d.splitlines() if 'TB_IndexElem' in l])"
```

## 项目内已封装的实体

若业务模块已有 Entity，字段名与 Java 类型可从 Entity 取（如
`isms6-system-apps/<modu>/isms6-<modu>-server/.../entity/`），但**长度与可空性仍以 ares 为准**。

## 拿不到就停

`FIELD_TYPE_UNKNOWN` / `SOURCE_MISSING`：表在 ares 中找不到，或字段类型推不出来时，
在文档里标「未知」并把问题抛给用户，不要用相近字段的类型顶上。
