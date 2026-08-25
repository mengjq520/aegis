# XML 安全编辑（自包含兜底方案）

当 `xml-encoding-safe-edit` 外部 skill 不可用时，使用本文档的方法修改 XML 文件。

## 策略选择

```
修改 XML 文件
│
├─ xml-encoding-safe-edit skill 存在？
│   └─ ✅ 优先使用外部 skill（支持 --list-procs / --search / --dry-run 完整功能）
│
└─ ❌ 外部 skill 不可用 → 使用本 skill 内嵌脚本
    └─ scripts/xml_safe_edit.py（Python，零依赖）
```

## 一、内嵌脚本 `scripts/xml_safe_edit.py`

位于 `tool-version-sync/references/scripts/xml_safe_edit.py`，Python 3 标准库，无需安装依赖。

### 1.1 基本用法

```bash
# 预检：统计锚点出现次数（改前必做）
python scripts/xml_safe_edit.py --file input.xml --old "text to replace" --count

# 单条替换
python scripts/xml_safe_edit.py --file input.xml --old "text to replace" --new "new text"

# 干跑（验证但不写文件）
python scripts/xml_safe_edit.py --file input.xml --old "text" --new "text" --dry-run

# 批量替换（JSON 文件）
python scripts/xml_safe_edit.py --file input.xml --edits /tmp/edits.json

# 搜索关键字
python scripts/xml_safe_edit.py --file input.xml --search "Proc ID="

# 列出所有 Proc ID
python scripts/xml_safe_edit.py --file input.xml --list-procs
```

### 1.2 批量替换 JSON 格式

```json
[
  {"old": "Size=\"128\"", "new": "Size=\"400\""},
  {
    "old": "insert into TB_Xxx",
    "new": "insert into TB_Xxx (new_field)",
    "scope": {"procId": "Add_Xxx"}
  },
  {
    "old": "OLD_SQL_FRAGMENT",
    "new": "NEW_SQL_FRAGMENT",
    "scope": {"procId": "Add_Xxx", "contentHeader": "insert into TB_Xxx"}
  }
]
```

- `old` / `new`：必填，要替换的文本
- `scope`：可选，限定替换范围
  - `{"procId": "Add_Xxx"}` — 仅在指定 Proc 内替换
  - `{"procId": "...", "contentHeader": "insert into"}` — 仅在 Proc 内某个 Content 内替换

### 1.3 编码检测

脚本按以下优先级自动检测文件编码：

1. XML 声明 `<?xml encoding="..."?>` → 优先使用声明编码
2. 中文文件（`gb2312` / `gbk`）→ 自动升级为 `gb18030`（超集，覆盖全部中文字符）
3. 无声明 → 尝试 `gb18030` → `gbk` → `utf-8` 逐级回退

**编码不变原则**：无论内部如何解码处理，写回时始终使用原文件声明的编码。

### 1.4 安全机制

| 机制 | 说明 |
|------|------|
| **锚点预检** | 替换前验证 `old` 在作用域内出现唯一一次，出现 0 次或多次时拒绝执行 |
| **自动备份** | 修改前自动创建 `.bak` 备份文件 |
| **失败回滚** | 写入失败时自动从 `.bak` 恢复原文件 |
| **XML 校验** | 修改后自动校验 CDATA 配对、Proc/Content/Trans 标签配对、外层 SELECT 前缀越界检测 |
| **干跑模式** | `--dry-run` 执行完整验证但不写入文件 |

---

## 二、手动 Python 内联代码（无脚本时）

当无法使用脚本文件时，直接在 Python 命令行执行以下模式：

### 2.1 编码安全读写模板

```python
# 读：检测编码 → 解码
import re

with open('target.xml', 'rb') as f:
    data = f.read()

# 从 XML 声明取编码
head = data[:200].decode('ascii', errors='ignore')
m = re.search(r'encoding="([^"]+)"', head)
declared = m.group(1).lower() if m else 'utf-8'

# gb2312/gbk 对生僻字会失败 → 用 gb18030 兜底
enc = 'gb18030' if declared in ('gb2312', 'gbk') else declared
text = data.decode(enc)

# --- 在此处做修改 ---
text = text.replace('old_text', 'new_text')

# 写回：原编码
out = text.encode(enc)
with open('target.xml', 'wb') as f:
    f.write(out)
```

### 2.2 锚点唯一性检查

```python
cnt = text.count('anchor_text')
assert cnt == 1, f"锚点出现 {cnt} 次，必须唯一"
```

### 2.3 Proc 级作用域替换

```python
import re

proc_id = 'Add_Xxx'
old_sql = 'from TB_Xxx'
new_sql = 'from TB_Xxx where new_flag=:new_flag'

# 找到 Proc 范围
start_pat = f'<Proc ID="{proc_id}"'
start = text.index(start_pat)
end = text.index('</Proc>', start) + len('</Proc>')
proc_text = text[start:end]

# 在 Proc 内替换
new_proc = proc_text.replace(old_sql, new_sql)
assert proc_text != new_proc  # 确保确实替换了
text = text[:start] + new_proc + text[end:]
```

### 2.4 CDATA / 标签配对检查

```python
# CDATA
assert data.count(b'<![CDATA[') == data.count(b']]>'), "CDATA 不匹配"

# Proc/Content 标签
import re
for tag in ['Proc', 'Content', 'Trans']:
    opens = len(re.findall(rb'<' + tag.encode(), data))
    closes = len(re.findall(rb'</' + tag.encode() + rb'>', data))
    assert opens == closes, f"{tag} 标签不匹配: {opens} vs {closes}"
```

### 2.5 外层 SELECT 前缀检测（UNION ALL 模式）

```python
import re

for cdata in re.findall(r'<!\[CDATA\[(.*?)\]\]>', text, re.S):
    fp = cdata.lower().find('from (')
    if fp > 0:
        outer = cdata[:fp]
        for pfx in ['tb.', 'a.', 'tbm.']:
            cnt = outer.count(pfx)
            assert cnt == 0, f"外层 SELECT 有 {cnt} 处 {pfx} 前缀 → ORA-00904"
```

---

## 三、编码安全铁律

### 3.1 禁止的行为

| ❌ 禁止 | 原因 | 替代 |
|--------|------|------|
| 用 Write/Edit 工具直接覆盖 GBK/GB2312 XML | 导致中文乱码 | 用本脚本或外部 skill |
| `open(file, 'r', encoding='utf-8')` 读 GBK 文件 | UnicodeDecodeError | 先检测声明编码 |
| 解码用 `gb2312` 优先 | 对生僻字报错 | 默认 `gb18030` 优先 |
| 修改后换编码写回 | 破坏文件编码一致性 | 用原编码 `wb` 写回 |
| 冲突文件内 grep 全文件判 HEAD | 命中 `=======` 区文本 | 只读 `<<<<<<<` 到 `=======` 区间 |

### 3.2 必须做到

- 每次修改前执行 `--count` 预检
- 每次修改后执行 CDATA 配对检查
- 每次修改后执行 Proc/Content 标签配对检查
- 涉及 UNION ALL 子查询时检查外层 SELECT 前缀

---

## 四、常见错误与对策

| 错误 | 原因 | 对策 |
|------|------|------|
| `UnicodeDecodeError: 'gb2312' codec can't decode byte 0xXX` | 文件含生僻字（如"崟"） | 用 `gb18030` 解码 |
| `OSError: [Errno 22] Invalid argument` 写回 | 路径含特殊字符 | 用 `rb`/`wb` 模式 + `os.path.abspath()` |
| 替换后中文乱码 | 用了 UTF-8 写回 GBK 文件 | 确认写回编码与声明一致 |
| `ORA-00904` 运行时错误 | 外层 SELECT 用了 `tb.` 前缀 | 运行外层前缀检测 |
| CDATA 内容丢失 | 替换文本横跨 CDATA 边界 | 锚点选在 CDATA 内部 |
| 替换没生效 | `old` 含不可见差异（全角/半角空格、Tab/空格、`\r\n`/`\n`） | 从文件直接复制 `old` |

---

## 五、与外部 skill 的差异

| 功能 | 外部 skill (xml-encoding-safe-edit) | 本脚本 (xml_safe_edit.py) |
|------|:---:|:---:|
| 编码自动检测 | ✅ | ✅ |
| 锚点唯一性预检 | ✅ | ✅ |
| CDATA/标签配对校验 | ✅ | ✅ |
| 外层 SELECT 前缀检测 | ✅ | ✅ |
| 干跑模式 | ✅ | ✅ |
| 自动备份/回滚 | ✅ | ✅ |
| Proc 列表 | ✅ | ✅ |
| 关键字搜索 | ✅ | ✅ |
| 损坏特征扫描 | ✅ | ✅ |
| PowerShell 脚本 | ✅ | ❌ |
| Bash 脚本 (iconv/perl) | ✅ | ❌ |
| xmllint 集成 | ✅ | ❌ |
| edits.json scope 支持 | ✅ (full) | ✅ (procId + contentHeader) |

**结论**：本脚本覆盖了核心 90% 的使用场景。外部 skill 在 PowerShell/Bash 原生脚本、xmllint 集成方面有额外优势。

> 同步 script 文件时，本文件（`xml_safe_edit.py`）必须在同一 `scripts/` 目录下，作为 `xml-edit.md` 的配套资源。
