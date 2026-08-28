# 同步后语法校验清单

## 校验策略

先结构后语义、先通用后专项、先自动后手动。

标记说明：
- 🤖 自动执行
- ✋ 提示用户手动执行
- 🔧 触发外部 skill

---

## 零、车道判定（先判车道再选检查深度）

| 车道 | 触发条件（来自 Phase 3a 矩阵 / Phase 4 执行记录） | 执行范围 |
|------|------|---------|
| **快车道** | cherry-pick 全程零冲突 + 矩阵无「已存在但内容不一致」 + 无手工 patch 合并 | 仅 🤖 基本语法（1.1/1.2、2.1/2.2/2.4/2.5、4.0、5.0），全过即收工 |
| **差异车道** | 任一命中：出现过冲突（含已解决）/ 矩阵「已存在但内容不一致」/ 手工 patch / 语义抽查不一致 / 目标分支缺依赖 | 基本语法 + ✋ 深度检查（1.3/1.5、2.3/2.6、三、4.1-4.4、5.1-5.2、六）+ ✋ 业务走查（八） |

> 多仓库逐仓库判定；用户拒绝的 ✋ 项记「未执行」，不视为通过。

---

## 一、通用快速检查

### 1.1 冲突标记残留 🤖

```bash
grep -rn "<<<<<<" --include="*.xml" --include="*.java" --include="*.cpp" --include="*.h"
# 必须为空
```

### 1.2 sed 残留 🤖

```bash
grep -rn "^n\s" *.java
# 必须为空（Git Bash sed \n 不转义的常见残留）
```

### 1.3 目标分支独有字段保留 ✋

逐文件对比同步前后 diff，确认目标分支独有的字段/条件分支/逻辑未被覆盖：
- Java：独有字段声明、getter/setter、业务逻辑分支
- XML：独有 Param、条件分支、Proc
- C++：独有成员变量、方法、条件分支

### 1.4 冲突文件 grep 安全规则 🤖

> **铁律**：冲突文件内不能用 grep 全文件判断 HEAD 是否已有某内容。

cherry-pick 产生冲突后，冲突文件 = HEAD 区块 + `=======` + incoming 区块。grep 扫描全文件会命中 incoming 侧文本，误判为「HEAD 已有」。

```bash
# ❌ 错误：冲突文件 grep 全文件
grep "import.*NewParam" conflicted_file.java  # 可能命中 incoming 侧 → 误判

# ✅ 正确：只检查 <<<<<<< 到 ======= 之间的 HEAD 侧内容
# 等效规则：HEAD 侧为空 → HEAD 无此内容 → 必须全部保留 incoming
```

检查方法：
```bash
# 1. 先确认所有冲突已解决
grep -c "<<<<<<" *.java *.xml
# 必须为 0

# 2. 再搜索确认所有新增内容都在最终文件中
grep -n "NewParam\|NewServiceResult" *.java
```

### 1.5 diff 驱动验证 ✋

> **铁律**：每个改动动作（含删除）都能在源 `git show <commit> -- <file>` 的 diff 找到对应行。找不到 = 多余改动。

```bash
# 逐文件对比源 diff 与目标 diff
git show <源提交> -- <文件>      # 源分支做了哪些 + 和 - 行
git diff <目标分支> -- <文件>     # 目标分支实际改了什么

# 删除类动作必须回溯到源 diff 的 - 行
# diff 里没有该 - 行 → 是目标分支独有字段 → 绝不删
```

检查要点：
- 源 diff 只有 `+` 行（纯新增）→ 目标 diff 也只应有 `+` 行，禁止出现 `-` 行
- 目标分支独有字段（源 diff 未涉及的字段/Proc/方法）→ 一律保留，禁止删除

---

## 二、XML 结构检查

### 2.1 CDATA 配对 🤖

```python
with open(xml_path, 'rb') as f:
    data = f.read()

open_count = data.count(b'<![CDATA[')
close_count = data.count(b']]>')
assert open_count == close_count, f"CDATA 不匹配: {open_count} vs {close_count}"
```

### 2.2 Proc 标签配对 🤖

```python
import re
proc_starts = len(re.findall(rb'<Proc\b', data))
proc_ends = len(re.findall(rb'</Proc>', data))
assert proc_starts == proc_ends, f"Proc 标签不匹配: {proc_starts} vs {proc_ends}"

content_starts = len(re.findall(rb'<Content\b', data))
content_ends = len(re.findall(rb'</Content>', data))
assert content_starts == content_ends, f"Content 标签不匹配"
```

### 2.3 外层 SELECT 前缀越界检测 🔧

> 触发 `sql-scan` skill 或手动脚本检查

```python
# 检查 UNION ALL 外层子查询模式中是否有越界前缀
# 规则：外层 SELECT 字段不能带 tb./a./tbm. 前缀
import re

for cdata in re.findall(rb'<!\[CDATA\[(.*?)\]\]>', data, re.S):
    content = cdata.decode('gb18030')
    # 找到 from ( 的位置
    fp = content.lower().find('from (')
    if fp > 0:
        outer = content[:fp]
        for pfx in ['tb.', 'a.', 'tbm.']:
            if pfx in outer:
                print(f"WARNING: 外层 SELECT 有 {pfx} 前缀 → 可能导致 ORA-00904")
```

### 2.4 编码完整性 🤖

```python
for enc in ['gb18030', 'gbk', 'gb2312']:
    try:
        data.decode(enc)
        print(f"编码 OK: {enc}")
        break
    except:
        print(f"编码失败: {enc}")
```

### 2.5 损坏特征扫描 🤖

```python
damage_patterns = [
    (b'..',       '双点号（可能为编码损坏或 Select 列末尾多余逗号）'),
    (b'tb.tb.',   '双前缀（编码损坏）'),
    (b',,',       '双逗号（编码损坏）'),
    (b'  as ',    '孤儿 as（可能前面缺逗号或字段名）'),
]
for pattern, desc in damage_patterns:
    count = data.count(pattern)
    if count > 0:
        print(f"WARNING: {desc} — 出现 {count} 次")
```

### 2.6 缩进 / 换行对齐 ✋

> **铁律**：插入 XML 片段必须以目标文件已有同级节点为缩进模板，禁止原样复制源分支缩进。

```bash
# 插入后确认无纯格式重排
git diff --stat -- <文件>        # 改动行数应 ≈ 源 diff 行数，异常膨胀 = 格式噪声
git diff -- <文件> | grep -c "^[+-]"   # 若 + 行远多于源 diff，说明格式被重排
```

检查要点：
- 缩进：照抄目标文件同级节点（Tab 或空格）的缩进宽度
- 换行符：统一 CRLF（Windows 环境）
- 空行：不增不减，源 diff 没加空行就不加空行

---

## 三、SQL 语义检查 🔧

> 触发 `sql-scan` skill 或 `tool-sqlscan-xml` skill，11 项检查

| # | 检查项 | 说明 |
|---|--------|------|
| 1 | INSERT 列数 = VALUES 占位符数 | 列和值一一对应 |
| 2 | SELECT 列数 = Param 声明数 | 列表中所有 Param 都应在 SELECT 中有对应列 |
| 3 | 字段与 `.table` 定义一致性 | 含 case when / 函数内字段 |
| 4 | 末尾分号检查 | SQL 末尾禁止带分号 |
| 5 | XML 转义检查 | `>` → `&gt;`；`<` → `&lt;` |
| 6 | 别名越界检查 | 外层 SELECT 引用内层不存在的别名 |
| 7 | 歧义列检查 | 多表 JOIN 时 bare 字段在多个表中存在 |
| 8 | UNION ALL 分支列数一致 | 各分支 SELECT 列数相同 |
| 9 | 聚合空值 NVL 包装 | SUM/AVG 参与运算时必须 NVL 处理 |
| 10 | 重复列检查 | 同一 SELECT 中字段名出现多次 |
| 11 | 来源表不足检查 | SELECT 字段无法从 FROM/JOIN 的表获取 |

---

## 四、Java 检查

### 4.0 基本语法自动检查 🤖（两车道必跑，秒级）

```bash
# 1. 大括号配对粗查（字符串/注释内的花括号可容忍误差，只看量级突变）
grep -o "{" <file>.java | wc -l
grep -o "}" <file>.java | wc -l
# 两者差值应为 0

# 2. diff 新增引用的 import 类在本仓库可解析
git diff <目标分支> -- <file>.java | grep "^+import"
# 逐个类名 glob 确认存在（同仓库或依赖仓库）

# 3. 方法签名不重复（见 4.4 的 grep -c 核对，快车道也要跑）
grep -c "public ServiceResult impXxx(" <file>.java
# 期望 ≤ 1
```

### 4.1 新增字段六点齐全 ✋

```
1. 字段声明     private Xxx fieldName = default;
2. clear()      this.fieldName = default;
3. toString()   .append("fieldName=").append(fieldName)
4. parse()      setFieldName(attrs.get("FIELD_NAME"))
5. getter       public Xxx getFieldName() { return fieldName; }
6. setter       public void setFieldName(Xxx fieldName) { this.fieldName = fieldName; }
```

### 4.2 Javadoc 存在性 ✋

```bash
grep -A1 "private.*newField\|public.*getNewField\|public.*setNewField" *.java
# 每个新增字段/方法上方必须有 /** */ 注释
```

### 4.3 跨仓库方法签名匹配 ✋

当 pub 仓库新增了 POJO 字段/方法，检查 base/investment 等调用方是否也需要更新。

```bash
# 搜索所有调用方
grep -rn "setNewField\|getNewField" E:/projects/fa6isgit/
```

### 4.4 方法签名数量核对 ✋

> **铁律**：Java 方法按完整方法体（`@Override` → 签名 → `{ }`）为单位复制；插入前 `grep -c` 确认目标方法名尚未出现，插入后签名数 = 源 diff 新增数。

```bash
# 插入前：目标方法名不应已存在
grep -c "public ServiceResult impXxx(" <文件>
# 期望 0（若 >0 说明已存在，禁止重复插入）

# 插入后：核对方法签名数量
grep -c "public ServiceResult impXxx(" <文件>
# 期望 = 源 diff 新增的方法数（通常 1）
```

检查要点：
- 以完整方法体为单位复制，不按方法名模糊定位（避免把相邻方法签名也复制进来）
- 插入后 `grep -c "public .*(" <文件>` 与源文件一致，一个不多一个不少

---

## 五、C++ 检查

### 5.0 基本语法自动检查 🤖（两车道必跑，秒级）

```bash
# 1. #include 相对路径目标存在（仅检查 "" 形式，<> 系统头跳过）
grep -n '#include "' <file>.cpp <file>.h
# 逐个相对路径 glob 确认文件存在

# 2. .h 守卫配对
grep -c "#ifndef" <file>.h    # 与 #define 数一致
grep -c "#endif"  <file>.h    # ≥ #ifndef 数（含其他条件编译）
```

### 5.1 编译验证 ✋

```bash
# 受影响模块逐模块编译
cmd.exe /c <module>/C/MakeC.bat
```

### 5.2 声明与实现配对

```
MV_*.h 中声明的方法 → MV_*.cpp 中必须有实现
MV_*.h 中声明的成员变量 → MV_*.cpp 中必须有初始化
```

---

## 六、前端检查 ✋

仅 `hui/` 有改动时执行：

```bash
cd hui/
npm run lint:es
npm run lint:style
```

---

## 七、校验结果输出格式

7 类问题分桶输出：

```
═══════════════════════════════════════
语法校验结果 — base/ 仓库
═══════════════════════════════════════

✅ 通用检查: 通过
✅ XML 结构: 通过
⚠️  SQL 语义: 2 warnings
   ├─ [别名越界] BondBase_DataSvr.xml:3814 — 外层 SELECT 有 tb. 前缀
   └─ [字段不一致] Stock_DataSvr.xml:1205 — 'new_field' 不在 .table 定义中
✅ Java 检查: 通过
✅ C++ 检查: 跳过（无改动）
✅ 前端检查: 跳过（无改动）

═══════════════════════════════════════
```

---

## 八、业务走查（设计出码识别）✋ 必须确认，费时间

### 8.1 设计出码识别（三条件，任一命中）

| # | 条件 | 来源 |
|---|------|------|
| 1 | 源提交信息含 `ai_pct:` 追踪行 | 源提交 message |
| 2 | 源提交信息含 `md:` 追踪行（设计文档路径） | 源提交 message |
| 3 | 用户明确说本次任务是设计出码 | 用户输入 |

**未命中 → 不提示、不处理。**

### 8.2 命中后的动作

1. 同步完成或 push 完成后，AskUserQuestion 提示是否需要业务走查（默认否）
2. 确认后调用 `aigc-coding` skill：
   - 走查基准 = `md:` 行指向的设计文档；无 `md:` 行则请用户提供任务设计方案
   - 走查对象 = 本次同步在目标分支的落地 diff
   - **只输出差异反馈**（设计 vs 落地的偏差清单），不自动改代码
3. 差异反馈交用户决策，不主动修复

### 8.3 角色侧重

| 角色 | 判定 | 走查深度 |
|------|------|---------|
| 主角色 | 改动文件数最多的技术面（Phase 1 用户指定可覆盖） | 走查 + 基本语法 + 深度语法全套 |
| 次角色 | 其余技术面 | 仅输出缺口提示（如「含 3 个 Java 文件，建议转 Java 角色确认」），不深入检查 |
