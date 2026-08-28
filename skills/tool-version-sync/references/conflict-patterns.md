# 冲突模式库

本文档从 [git-sync.md](git-sync.md) §五拆出并扩展，覆盖所有已知的跨版本同步冲突模式。

---

## 模式 1：Java POJO 字段新增

**场景**：目标分支在同样位置已有独有字段，源分支新增另一个字段。

```java
// HEAD (目标分支):
@XStreamAlias("BELONG_GRADE")
private String belongGrade = "";

// 源分支 incoming:
@XStreamAlias("ADJUSTSHARE_FLAG")
@XStreamConverter(IntegerConverter.class)
private Integer adjustshareFlag = 0;

// 解决：保留两者
@XStreamAlias("BELONG_GRADE")
private String belongGrade = "";

@XStreamAlias("ADJUSTSHARE_FLAG")
@XStreamConverter(IntegerConverter.class)
private Integer adjustshareFlag = 0;
```

**需要同步检查的 6 个位置**（找到 `belongGrade` 锚点，在其后追加）：
1. 字段声明
2. `clear()` 方法中的 null 赋值
3. `toString()` 中的拼接
4. `parse()` 中的属性读取
5. Getter
6. Setter

---

## 模式 2：XML DataService Proc 字段扩展

**场景**：目标分支的 Proc 在末尾已有扩展字段，源分支在同样 Proc 中新增字段。

```sql
-- HEAD (目标分支) SELECT 末尾:
                    description,
                    belong_grade       -- 最后列，无逗号
                ) values (

-- 需要变为：
                    description,
                    belong_grade,      -- 不再是最后，补逗号
                    adjustshare_flag   -- 新最后列，无逗号
                ) values (
```

**需要修改的 5 个位置**（每个 Proc）：
1. `Param` 声明（`<Param Code="adjustshare_flag" .../>`）
2. `SELECT` 列名（加列 + 前一个字段补逗号）
3. `VALUES` 占位符（加 `:adjustshare_flag` + 前一个补逗号）
4. 批量 Proc 的 `Param`（`ValuePath="ROW[#Index]/@ADJUSTSHARE_FLAG"`）
5. `InnerMethod` 参数（`ADJUSTSHARE_FLAG="@adjustshare_flag"`）

---

## 模式 3：Java 入口 ywdm 字符串追加

**场景**：目标分支在 ywdm 字符串中已有扩展 ywdm（如 `'40'` 条件逻辑），源分支追加 `'193'`。

```java
// HEAD: 有 '40' 条件逻辑
String zcglcpYwdm = "...'191'";
if (condition) {
    zcglcpYwdm = "...'191','40'";
}

// 解决：两个分支都加 '193'
String zcglcpYwdm = "...'191','193'";
if (condition) {
    zcglcpYwdm = "...'191','193','40'";
}
```

---

## 模式 4：XML 单行属性级版本差异

**场景**：同一 XML 行的不同属性在两个分支有独立演化，cherry-pick 时整行冲突。

```xml
<!-- HEAD (目标分支) -->
<ROW ... PARAM_CONTENT="0:不更新;1:更新全部" ... IS_REQUIRED="false" .../>

<!-- 源分支 incoming -->
<ROW ... PARAM_CONTENT="0:不更新;1:更新全部;2:基金产品" ... IS_REQUIRED="true" .../>
```

**冲突特征**：整行级的 `<<<<<<<` / `=======` / `>>>>>>>` 标记，不是块级代码冲突。

**解决原则**：
1. **属性粒度合并**：目标分支独有属性值保留目标分支的，源分支改动属性取源分支的
2. 上例中：`IS_REQUIRED` 保留 `"false"`（目标分支独有），`PARAM_CONTENT` 取 `";2:基金产品"`（源分支新增）
3. 两行只在冲突的属性上有差异，其余属性相同

**操作方式**：

```python
# 用 Python 解码 XML（注意编码 → 优先 gb18030）
text = data.decode('gb18030')

# 构造合并行：取 HEAD 的 IS_REQUIRED + incoming 的 PARAM_CONTENT
merged = '<ROW ... IS_REQUIRED="false" ... PARAM_CONTENT="...;2:基金产品" .../>'

# 替换冲突块
old_block = text[conflict_start:conflict_end]  # 含 <<<<<<< HEAD ... >>>>>>>
text = text.replace(old_block, merged)

# 写回同编码
open(path, 'wb').write(text.encode('gb18030'))
```

> **禁止**：用 Write/Edit 工具直接覆盖 GBK XML——会按 UTF-8 编码写入，导致中文乱码。

---

## 模式 5：C++ 方法签名差异

**场景**：源分支调用的方法有 8 个参数，但目标分支同一方法已被重构为 10 个参数。

```cpp
// 源分支 (FA6.0.IS.V202502.02.016-dev):
tiAimsOutzgService.getInvestMap(defaultAm, fundId, tradeDate,
    securityCode, marketNo, category, tzlx, tzlxNew);  // 8 params

// 目标分支 (IS-dev):
tiAimsOutzgService.getInvestMap(defaultAm, fundId, tradeDate,
    securityCode, marketNo, assetType, assetEx2, shareholderCode,
    tzlx, tzlxNew);  // 10 params — 多了 assetEx2 + shareholderCode
```

**根因**：目标分支在源分支切出后重构了方法签名，新增了必填参数。

**对策**：
1. cherry-pick 后**逐方法核验参数匹配**（IDE 编译错误会报告）
2. 参考同模块现有同类调用方式
3. 缺失的参数优先从上下文取，或传空字符串兜底

---

## 模式 6：SQL SELECT 列顺序差异

**场景**：同一 Proc 在两个分支的 SELECT 列顺序不同（某个分支在中间插入了新列）。

```sql
-- 目标分支 SELECT:
select a.fund_id, a.security_code, a.belong_grade, a.trade_date, ...

-- 源分支 SELECT:
select a.fund_id, a.security_code, a.trade_date, ...
```

**对策**：
1. 不能直接 cherry-pick（会导致列错位）
2. 手动在目标分支 SELECT 对应位置插入源分支新增的列
3. 同时检查 VALUES / Param / InnerMethod 的对应位置
4. 插入后验证 SELECT 列数 = Param 数

---

## 模式 7：前端 Vue 组件 prop/data 差异

**场景**：同一 Vue 组件在两个分支有独立的 prop 和 data 扩展。

```javascript
// 目标分支:
props: { formData: Object, isChangwai: Boolean },
data() { return { clearingSource: '', belongGrade: '' } }

// 源分支:
props: { formData: Object },
data() { return { adjustshareFlag: 0 } }
```

**对策**：
1. 属性粒度合并：目标分支 prop/data 全部保留，源分支新增的追加
2. 检查 computed / watch / methods 中是否有对新字段的引用
3. 检查模板中是否绑定了新字段
4. 运行 `npm run lint:es` 确认无语法错误

---

## 模式 8：冲突文件内 grep 误判 — Java import 丢失

**场景**：cherry-pick 产生冲突后，用 `grep` 检查冲突文件判断 HEAD 是否已有某个 import/字段/方法，grep 命中 `=======` 下方的 incoming 文本，误判为「HEAD 已有」，删除 incoming 新增内容，导致编译错误。

```
<<<<<<< HEAD           ← HEAD 此处为空
=======
import ...Param;       ← grep 命中这里，误以为是 HEAD 的内容
import ...ServiceResult;
>>>>>>>>
```

**根因**：冲突文件 = HEAD 区块 + `=======` + incoming 区块三方叠加。grep 扫描全文件，无法区分命中的行属于 HEAD 还是 incoming。

**核心规则**：

> **判断 HEAD 是否有某内容时，只读取 `<<<<<<<` 到 `=======` 之间的 HEAD 侧内容。禁止 grep 全文件。**

**等效判断**：`<<<<<<< HEAD` 到 `=======` 之间为空或仅有空白 → HEAD 无此内容 → 必须全部接受 incoming。

### 典型子场景

#### 8.1 Java import 丢失

```java
// 冲突文件内容：
<<<<<<< HEAD
import ...ExistingDto;       // ← HEAD 唯一 import
=======
import ...ExistingDto;       // ← grep 命中这行
import ...NewParam;          // ← 和这行，以为是 HEAD 内容
import ...NewServiceResult;  // ← 实际是 incoming 新增的！
>>>>>>>>

// ❌ 错误做法：
//    1. grep "import.*NewParam" conflicted_file.java  → 命中
//    2. 误判：HEAD 已有 NewParam import
//    3. 删除 incoming 的 NewParam 和 ServiceResult import
//    4. 编译失败：找不到 NewParam 和 ServiceResult 类

// ✅ 正确做法：
//    1. 只看 <<<<<<< HEAD 到 ======= 之间 → 只有 ExistingDto
//    2. HEAD 无 NewParam/ServiceResult → 全部保留 incoming 的新增 import
```

#### 8.2 Java 字段/方法声明丢失

```java
<<<<<<< HEAD
    private String belongGrade = "";     // ← HEAD 独有字段
=======
    private String belongGrade = "";
    private Integer newField = 0;        // ← grep 命中，误判 HEAD 已有
    private String anotherNew = "";      // ← grep 命中，误判 HEAD 已有
>>>>>>>>

// ❌ 错误：grep 全文件 → 以为 HEAD 已有 newField → 删除 → NPE
// ✅ 正确：HEAD 侧只有 belongGrade → newField/anotherNew 都是 incoming 新增 → 全部保留
```

#### 8.3 Java 方法内新增逻辑丢失

```java
<<<<<<< HEAD
    public void deal() {
        existingLogic();               // ← HEAD 原有
=======
    public void deal() {
        existingLogic();
        newValidationStep();           // ← grep 命中，误判 HEAD 已有
        newDataProcess();              // ← grep 命中，误判 HEAD 已有
>>>>>>>>

// ❌ 错误：grep 全文件 → 以为 HEAD 已有 newValidationStep → 删除 → 逻辑缺失
// ✅ 正确：HEAD 侧只有 existingLogic → newValidationStep/newDataProcess 都来自 incoming
```

### 对策

1. **禁止 grep 全文件判来源**：冲突文件永远不能用 `grep` 判断 HEAD 侧内容
2. **只读 HEAD 区间**：用 Python 提取 `<<<<<<<` 到 `=======` 之间的文本，在此区间内搜索
3. **空区间 = 全部接受**：HEAD 侧为空 → incoming 新增的全部内容都必须保留
4. **冲突解决后验证**：`grep -c "<<<<<<" file` 必须为 0，再 `grep` 确认所有新增内容都在最终文件中

```python
# 安全提取 HEAD 侧内容的 Python 片段
import re

def get_head_content(conflict_text):
    """从冲突文本中只提取 HEAD 侧内容"""
    parts = re.split(r'^=======\s*$', conflict_text, flags=re.MULTILINE)
    head_part = parts[0]
    head_part = re.sub(r'^<<<<<<< .*?\n', '', head_part)
    return head_part

# 使用示例
head_content = get_head_content(conflict_block)
if 'NewParam' in head_content:
    print("HEAD 已有 NewParam")     # 可信
else:
    print("HEAD 无 NewParam → 必须保留 incoming 的新增")  # 可信
```

> **铁律**：冲突文件 grep 不可信。HEAD 侧为空 = HEAD 没有 = 全部保留。

---

## 通用冲突处理原则

1. **目标分支独有 → 保留**：任何目标分支独有的字段、逻辑、条件分支都不能被覆盖
2. **源分支新增 → 合入**：在正确位置（通常末尾或锚点后）插入
3. **版本差异 > 源分支值 → 跳过**：如 Size 500 > 400，不降级
4. **编码安全**：XML 文件必须用 Python `rb`→decode→str.replace→encode→`wb`，优先 gb18030
5. **每步验证**：每次修改后 `grep` 确认无残留冲突标记、字段位置正确

---

## 模式 9：多段式 XML 文件增量提取 → 段落遗漏

**场景**：同一个 XML 文件中有多个独立段落都需要新增同名字段/表，增量提取时只关注了最复杂的段落，漏了其他简单段落。

```
HengTaiInterface_Imp.xml 结构:
  ┌─ 段落 1: Simple Table 定义 (第 1-200 行)        ← 容易被忽略！
  │   <Table Name="TI_HtITSwapGZ" Desc="">
  │     <Field Name="rec_id" Size="64"/>
  │     <Field Name="security_code" Size="64"/>
  │     ...
  │   </Table>
  │
  └─ 段落 2: ExtTable/InnerTable/Pipe/DealData       ← 主要关注区
      <ExtTable Name="TI_HtITSwapGZ">
        <Field Name="rec_id" Size="64" Desc="主键" From="REC_ID"/>
        ...
      </ExtTable>
      <InnerTable Name="TI_HtITSwapGZ">...</InnerTable>
      <Pipe Name="PI_HtITSwapGZ">...</Pipe>
      <DealData Name="TI_HtITSwapGZ" Function="SaveTIHtITSwapGZ"/>
```

**根因**：
1. 增量提取时按关键词（如 `itswapgz`）搜索，找到段落 2 后停止搜索
2. 段落 1 的 `<Table Name="TI_HtITSwapGZ">` 和段落 2 的 `<ExtTable Name="TI_HtITSwapGZ">` 共用同一关键词
3. 如果只 grep 到一个匹配就动手，必然漏段落

**诊断方法**：

```bash
# 1. 统计源文件中关键词出现次数
git cat-file -p <源提交>:<文件路径> | grep -ci "itswapgz"
# → 13  (源文件有 13 处引用)

# 2. 统计工作树文件中关键词出现次数
grep -ci "itswapgz" <文件路径>
# → 12  (工作树只有 12 处 — 差 1 处，说明有遗漏！)
```

**对策**：

1. **增量提取前**：统计源文件中每个目标关键词的出现次数作为基准
2. **增量提取后**：统计工作树中同一关键词的出现次数，**必须与源文件一致**
3. **不一致的处理**：
   - 先 `grep -ni <keyword> <源文件>` 找出所有出现位置
   - 再 `grep -ni <keyword> <工作树文件>` 对比
   - 定位缺失的段落，补提
4. **常见多段落模式**（数据库导入 XML 典型）：
   - 简单 Table 定义 (`<Table Name="TI_xxx">`)
   - ExtTable 映射 (`<ExtTable Name="TI_xxx">`)
   - InnerTable 定义 (`<InnerTable Name="TI_xxx">`)
   - Pipe 管道 (`<Pipe Name="PI_xxx">`)
   - DealData 处理函数 (`<DealData ... Function="SaveTIxxx">`)
   - SQL*Loader IMP Proc (`<Proc ID="IMP_TIxxx">`)
   - 数据浏览 Load Proc (`<Proc ID="Load_FileData_TIxxx">`)
   - FileDataMappingDefinition 表头定义

### 验证脚本

```bash
# 对每个新增的表/接口关键词执行：
SRC_FILE=$(git cat-file -p <源提交>:<文件路径>)
WT_FILE=$(cat <工作树文件路径>)

for keyword in "itswapgz" "itswapcx"; do
  src_count=$(echo "$SRC_FILE" | grep -ci "$keyword")
  wt_count=$(echo "$WT_FILE" | grep -ci "$keyword")
  if [ "$src_count" != "$wt_count" ]; then
    echo "🚨 $keyword: 源=$src_count, 工作树=$wt_count — 有遗漏！"
  else
    echo "✅ $keyword: $src_count — 一致"
  fi
done
```

> **铁律**：同一文件中多段落都引用同一关键词时，用出现次数做全覆盖验证。次数不一致 = 有段落遗漏 = 没做完。

---

## 通用冲突处理原则
