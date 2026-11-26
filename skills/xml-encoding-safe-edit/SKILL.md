---
name: xml-encoding-safe-edit
type: skill
description: 安全修改非 UTF-8 编码（GB2312/GBK 等）的 XML 文件，保留原编码避免中文乱码。当用户请求修改 .xml 文件、文件首行声明 encoding="GB2312"/encoding="GBK"，或 XML 修改后出现中文乱码时使用此 skill。脚本完成预检、备份、字节级替换、XML 校验、失败回滚、.bak 清理。**Agent 通用**：所有路径都相对本 SKILL.md 所在目录，无需任何环境配置。
version: 1.0.0
status: stable
responsibility: 安全修改非 UTF-8 编码的 XML 文件并保持原字符集
targets: [claude, cursor]
tier: optional
risk: low
triggers:
  - 修改 xml
  - xml 乱码
  - xml-encoding-safe-edit
  - xml 编码
scripts:
  - scripts/xml_edit.sh
  - scripts/xml_edit.ps1
inputs:
  - name: file
    required: true
    description: 目标 XML 文件路径
  - name: old
    required: false
    description: 待替换的唯一候选锚点
  - name: new
    required: false
    description: 替换后的新文本内容
outputs:
  - name: edit_result
    format: both
    description: XML 安全替换结果与字节变化摘要
boundaries:
  - 禁止跳过 preflight 校验直接修改
  - 仅对匹配到的唯一锚点做精确替换
  - 出现任何异常自动回滚并保持原编码不变
failure_codes:
  - code: ANCHOR_NOT_FOUND
    meaning: 候选锚点未找到 (count=0)
  - code: ANCHOR_DUPLICATE
    meaning: 候选锚点不唯一 (count>1)
  - code: XML_VALIDATION_FAILED
    meaning: XML 结构破坏或校验失败
gates:
  - xml-safe-confirm
---

# XML 编码安全修改（跨平台）

**工作原理**：读取原始字节 → 按 XML 声明中的 encoding 解码 → 字符串替换 → 重新编码写回，XML 头部 `encoding` 声明始终不变。

## 跨平台脚本选择

| 平台 | 脚本 | 依赖 |
|---|---|---|
| macOS / Linux | `scripts/xml_edit.sh` | bash、iconv、perl（均系统自带）；xmllint 可选 |
| Windows | `scripts/xml_edit.ps1` | PowerShell 5.1+（系统自带）或 PowerShell Core 7+ |

两个脚本接口完全对应，仅调用方式不同：

```bash
# macOS / Linux
bash scripts/xml_edit.sh  --file FILE --old "旧文本" --new "新文本"

# Windows (PowerShell)
pwsh scripts/xml_edit.ps1 -File  FILE -Old  "旧文本" -New  "新文本"
```

> Windows 首次运行若提示执行策略限制，执行：
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

---

## 工作流

### 第 -1 步：确认目标 Proc（防止跨 Proc 误匹配）

```bash
# macOS/Linux
bash scripts/xml_edit.sh --file path/to/file.xml --list-procs
bash scripts/xml_edit.sh --file path/to/file.xml --search 'Care_Auditreport' --before 2 --after 3

# Windows
pwsh scripts/xml_edit.ps1 -File path/to/file.xml -ListProcs
pwsh scripts/xml_edit.ps1 -File path/to/file.xml -Search 'Care_Auditreport' -Before 2 -After 3
```

### 第 0 步：预检锚点唯一性（必做）

```bash
# macOS/Linux — 单条
bash scripts/xml_edit.sh --file path/to/file.xml --old "候选锚点" --new "新内容" --count

# macOS/Linux — 多条
bash scripts/xml_edit.sh --file path/to/file.xml --edits /tmp/edits.json --count

# Windows — 单条
pwsh scripts/xml_edit.ps1 -File path/to/file.xml -Old "候选锚点" -New "新内容" -Count

# Windows — 多条（内置 JSON 解析，不需要 jq）
pwsh scripts/xml_edit.ps1 -File path/to/file.xml -Edits edits.json -Count
```

`--count` 输出含义：

- `[OK]   count=  1`：锚点唯一，可以修改
- `[MISS] count=0`：**锚点没找到**，先用 `--search` 确认目标行，再把输出原文复制进 `--old`
- `[DUP]  count=N`：锚点重复，扩入上一行或下一行内容使其唯一

### 第 1 步：dry-run 模拟（推荐）

```bash
# macOS/Linux
bash scripts/xml_edit.sh --file path/to/file.xml --old "旧文本" --new "新文本" --dry-run

# Windows
pwsh scripts/xml_edit.ps1 -File path/to/file.xml -Old "旧文本" -New "新文本" -DryRun
```

### 第 2 步：正式执行

```bash
# macOS/Linux
bash scripts/xml_edit.sh --file path/to/file.xml --old "旧文本" --new "新文本"

# Windows
pwsh scripts/xml_edit.ps1 -File path/to/file.xml -Old "旧文本" -New "新文本"
```

### 第 3 步：校验输出

必须看到：

- `[OK]   preflight: N anchor(s) each occur exactly once`
- `[OK]   edit #N: XB -> YB`
- `[OK]   xmllint: XML OK`
- `[DONE] N edit(s) applied successfully`

任何异常都会**先回滚原文件，再清理 .bak**，原文件字节级不变。

---

## CLI 参数对照表

| 功能 | macOS/Linux | Windows |
|---|---|---|
| 指定文件 | `--file FILE` | `-File FILE` |
| 单条替换 | `--old TEXT --new TEXT` | `-Old TEXT -New TEXT` |
| 多条替换 | `--edits FILE.json` | `-Edits FILE.json` |
| 仅计数 | `--count` | `-Count` |
| 模拟运行 | `--dry-run` | `-DryRun` |
| 搜索关键字 | `--search KW` | `-Search KW` |
| 上下文行数 | `--before N --after N` | `-Before N -After N` |
| 列出 Proc | `--list-procs` | `-ListProcs` |
| 跳过校验 | `--no-validate` | `-NoValidate` |
| 保留备份 | `--keep-backup` | `-KeepBackup` |

macOS/Linux 多条修改需要 `jq`（`brew install jq`）；Windows 内置 PowerShell `ConvertFrom-Json`，无需额外安装。

---

## 锚点选择规则

每条 edit 的 `old` 必须在文件中**恰好出现 1 次**。

### 三类高频锚点错误及对策

| 错误类型            | 典型表现         | 对策                                         |
| ------------------- | ---------------- | -------------------------------------------- |
| 过短锚点            | `[DUP] count=7`  | 搭配上/下一行（含 Proc 专属字段）            |
| 行首空白/换行不匹配 | `[MISS] count=0` | **不要**扩大锚点；先用 `--search` 确认目标行 |
| 跨 Proc 误匹配      | 同字段在 3+ Proc | 锚点中含 Proc ID 或 Proc 专属属性值          |

**核心原则**：`count=0` 是"找不到"，扩展锚点只会让"找不到"更找不到。先用 `--search` 拿到真实行内容再构造锚点。

---

## 备份文件 (.bak) 行为

- 默认在写入前生成 `xxx.xml.bak`，成功后清理；`--keep-backup` / `-KeepBackup` 可保留
- 若 `.bak` 已存在（上次失败遗留），新备份自动加时间戳
- `--count` / `--dry-run` 不生成 `.bak`，原文件零修改

## 禁止行为

- 禁止对非 UTF-8 XML 使用 Write / StrReplace 工具（默认写 UTF-8 导致乱码）
- 禁止跳过 `--count` / `-Count` 预检直接批量替换
- 看到 `[MISS] count=0` 时禁止"扩展锚点试错"；必须先用 `--search` 找到真实行再构造锚点

## 故障排查

| 现象 | 含义 | 处理 |
|---|---|---|
| `[MISS] count=0` | 锚点没找到（空白、换行、拼写错误、已修改） | 用 `--search` 找真实行，把输出原文复制进 `--old` |
| `[DUP]  count=N` | 锚点不唯一（SQL 模式重复） | 扩入上一行或下一行，或包含 Proc ID 属性 |
| `iconv 解码失败`（Linux） | 文件实际编码与 XML 声明不符 | `file -I path/to/file.xml` 确认实际编码 |
| `不支持的编码`（Windows） | .NET 不认识该编码名 | 使用 `GB18030` 替代 `GB2312`（超集，兼容） |
| XML 校验失败 | 替换破坏 XML 结构 | 已自动回滚；检查 `--new` 是否漏 `>` 或 `]]>` |
| IDE 显示乱码 | 工作区未配置编码 | `.vscode/settings.json` 加 `"[xml]": { "files.encoding": "gb2312" }` |
