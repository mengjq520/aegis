# Git → Git 版本同步流程

## 一、前置确认

动手前必须先明确以下 4 项，缺一不可：

| 项目 | 说明 | 示例 |
|------|------|------|
| 源分支 | 提交所在的分支名 | `FA6.0.IS.V202502.02.016-dev` |
| 目标分支 | 要合入的分支名 | `IS-dev` |
| 过滤关键字 | 提交说明中的唯一标识 | `202602054457` 或 `T202602113767-8` |
| 提交人 | 作者域账号 | `xuty31089` |

> **注意**：当前工作区是多仓库聚合工程，`base/`、`pub/`、`investment/` 等各自是独立的 git 仓库。需要**逐仓库**切换目录执行同步。

---

## 二、查找提交

### 2.1 批量扫描（推荐）

一次扫描所有目标仓库，快速确定范围：

```bash
# 批量扫描所有仓库，汇总匹配提交
for repo in base pub investment management report tax db-tools; do
  cd E:/projects/fa6isgit/$repo 2>/dev/null || continue
  result=$(git log --oneline --all --author="<作者>" --grep="<关键字>" 2>&1)
  if [ -n "$result" ]; then
    echo "=== $repo (branch: $(git branch --show-current)) ==="
    echo "$result"
  fi
done
```

> 空结果的仓库不输出，避免干扰。后续只对有匹配提交的仓库做深入分析。

### 2.2 逐个仓库（备选）

```bash
# 进入目标仓库
cd E:/projects/fa6isgit/<仓库名>    # 如 base、pub

# 确认当前分支
git branch --show-current

# 按关键字 + 作者搜索所有分支的提交
git log --oneline --all --author="<作者>" --grep="<关键字>"
```

### 2.3 空仓库快速判定

源分支存在但无匹配提交的仓库 → **立即跳过**，不需要：
- ~~再次扩大搜索~~（`--all` 已覆盖全部分支）
- ~~逐分支 grep 确认~~（`git log --all` 已穷举）
- ~~检查源分支存在性~~（匹配提交为空即无需同步）

### 确认提交所在分支

```bash
git branch -a --contains <commit_id>
```

### 确认目标分支是否已有

```bash
git log --oneline <目标分支> --grep="<关键字>"
# 空输出 = 尚未同步
```

---

## 三、分析提交

### 查看每个提交的改动范围

```bash
git diff-tree --stat --no-commit-id <commit_id>
```

### 查看完整 diff（了解修改模式）

```bash
git show <commit_id> -- <文件路径>
```

### 判断冲突风险

重点关注：
- 目标分支是否在同样位置新增了其他字段/逻辑
- 文件编码是否为非 UTF-8（GB2312/GBK/GB18030 XML 要特别小心）
- 是否有 EOL 差异（CRLF vs LF）

### XML 编码处理

FA6 历史 XML 文件存在多种中文编码，Python 解码时按以下顺序尝试：

```python
for enc in ['gb18030', 'gbk', 'gb2312']:  # gb18030 是 GBK 超集，优先
    try:
        text = data.decode(enc)
        break
    except: pass
```

> **默认用 gb18030**：它是 GB2312 的超集，覆盖全部中文字符。gb2312 和 gbk 对生僻字会解码失败。
>
> **兜底方案**：若 `xml-encoding-safe-edit` skill 不可用，使用本 skill 内嵌的 [xml-edit.md](xml-edit.md) 完成编码安全编辑。

---

## 四、同步策略选择

根据改动复杂度选择策略：

### 策略 A：直接 cherry-pick（改动简单、无冲突预期）

```bash
git cherry-pick <commit_id>
```

适用：新增独立文件、简单字段追加、上下文无重叠。

### 策略 B：cherry-pick + 冲突解决（有冲突但模式清晰）

```bash
git cherry-pick <commit_id>
# 解决冲突 → git add → git cherry-pick --continue
```

适用：IS-dev 在同样位置有扩展字段，需要保留双方的字段。

**冲突解决原则**：
1. 保留目标分支独有字段（如 `belong_grade`、`clearing_source`、`saleinst_code`）
2. 同时加入源分支新增字段（如 `adjustshare_flag`）
3. SQL 逗号必须正确处理：新增字段在末尾则不加逗号，其前一个字段需要补逗号

### 策略 C：手动增量修改（cherry-pick 引入大量非必要变更）

当 cherry-pick 导致大量 proc 描述、缩进等非必要变更时：

```bash
# 恢复目标文件到 HEAD
git checkout HEAD -- <文件>

# 按原始提交 diff 逐处手动添加改动
# 每步操作后验证：
grep -c "adjustshare_flag" <文件>
grep -c "<<<<<<" <文件>     # 确保无残留冲突标记
```

适用：XML 文件修改较多、源分支与目标分支格式差异大。

---

## 五、冲突处理

冲突模式与解决方案已迁至独立文档 [conflict-patterns.md](conflict-patterns.md)，涵盖 8 种模式：

| 模式 | 场景 | 详见 |
|------|------|------|
| 1 | Java POJO 字段新增 | conflict-patterns.md §模式1 |
| 2 | XML DataService Proc 字段扩展 | conflict-patterns.md §模式2 |
| 3 | Java 入口 ywdm 字符串追加 | conflict-patterns.md §模式3 |
| 4 | XML 单行属性级版本差异 | conflict-patterns.md §模式4 |
| 5 | C++ 方法签名差异 | conflict-patterns.md §模式5 |
| 6 | SQL SELECT 列顺序差异 | conflict-patterns.md §模式6 |
| 7 | 前端 Vue 组件 prop/data 差异 | conflict-patterns.md §模式7 |
| 8 | 冲突文件 grep 误判 / Java import 丢失 | conflict-patterns.md §模式8 |

---

## 六、操作要点

### XML 文件处理

1. **禁止直接用 Write/Edit 覆盖 GB2312/GBK XML**
   - 优先用 `xml-encoding-safe-edit` skill
   - 若外部 skill 不可用 → 兜底用本 skill 内嵌的 [xml-edit.md](xml-edit.md) 脚本
2. 对于简单的字段插入，可用 `sed` 从底向上操作，避免行号偏移
3. 每次 sed 操作后验证上下文

### 从底向上插入（防止行号偏移）

```bash
# 先处理行号大的，再处理行号小的
sed -i '3870 a\<新行>' file.xml    # 最大行号
sed -i '3829 a\<新行>' file.xml
# ... 逐级向上
sed -i '3387 a\<新行>' file.xml    # 最小行号
```

### 逐一验证

```bash
# 每步操作后检查
grep -c "<<<<<<" file.xml   # 应为 0
grep -n "新字段" file.xml   # 确认位置正确

# SELECT/VALUES 逗号专项检查
grep -B1 "adjustshare_flag" file.xml | grep -v "adjustshare_flag"
# 确保 adjustshare_flag 前一个字段有逗号，adjustshare_flag 本身在 VALUES/SELECT 末尾无逗号
```

### sed 转义注意事项

在 bash sed 中：
- `\t` 不是制表符，要用字面量 Tab 或空格
- `\b` 会被消费，需要用 `\\\b` 或直接用 Edit 工具
- 单引号内用 `'"'"'` 转义

> **推荐**：对于包含特殊字符的行，优先用 Edit 工具替代 sed。

---

## 七、提交与验证

### 7.1 基本提交流程

```bash
# 查看最终 diff
git diff --stat

# 确认无冲突标记
grep -r "<<<<<<" <修改的文件>

# 添加到暂存区并继续
git add <文件>
git cherry-pick --continue --no-edit

# 验证提交已在目标分支
git log --oneline -5
```

### 7.2 提交信息格式

提交信息必须符合 6 行标准格式，详见 [commit-format.md](commit-format.md)。

### 7.3 语法校验

同步后必须执行完整校验，详见 [validation-checklist.md](validation-checklist.md)。

---

## 八、cherry-pick 后提交调整

cherry-pick 完成后，用户可能要求调整提交信息或合并提交。以下操作为**可选步骤**，仅在用户明确要求时执行。提交信息格式规范详见 [commit-format.md](commit-format.md)。

### 8.1 修改任务单号

当用户要求使用不同的任务单号（如基线任务单号 `T202605293894-7` 替代源提交的 `T202605293894-8`）时：

```bash
# N = cherry-pick 引入的提交数量
# 1. 备份当前状态
git branch backup-before-reword

# 2. 软重置到 cherry-pick 之前（保留所有改动在暂存区）
git reset --soft HEAD~N

# 3. 如果只有一个提交，直接重新提交
git commit -m "修改单编号：<新编号> 缺陷编号： 任务编号：<新编号> 需求编号：<需求编号> 修改补充说明：<原说明>"

# 4. 如果有多个提交需要拆分还原，先取消暂存部分文件
git reset HEAD -- <第二批文件路径>
git commit -m "<第一批提交信息>"
git add <第二批文件路径>
git commit -m "<第二批提交信息>"
```

**要点**：
- `git reset --soft` 保留所有改动在暂存区，不会丢失代码
- 提前 `git branch backup-xxx` 创建备份分支，出错可 `git reset --hard backup-xxx` 恢复
- 提交信息格式与源提交保持一致，仅替换修改单编号和任务编号
- 多提交拆分时，按源提交的文件分组逐一还原

### 8.2 合并多个提交为一个

当用户要求将多个 cherry-pick 提交合并为一条记录时：

```bash
# N = 要合并的提交数量
git reset --soft HEAD~N
git commit -m "<合并后的提交信息>"
```

**要点**：
- 合并后 `git log` 只显示一条提交
- 如同时需要修改任务单号，在合并时一并使用新的提交信息
- 合并后需重新确认远程分支领先提交数（`git status`）

---

## 九、当前工作区仓库清单

> 完整仓库发现与分类见 [repo-config.md](repo-config.md)。

| 目录 | 说明 | 当前分支 |
|------|------|---------|
| `E:\projects\fa6isgit\base\` | 基础数据 & 接口模块 | IS-dev |
| `E:\projects\fa6isgit\pub\` | 公共模块 & RPC 层 | IS-dev |
| `E:\projects\fa6isgit\hui\` | 前端主工程 | — |
| `E:\projects\fa6isgit\investment\` | 估值核算模块 | — |
| `E:\projects\fa6isgit\management\` | 管理模块 | — |
| `E:\projects\fa6isgit\db-tools\` | 数据库工具 | — |

## 十、已知源版本分支

| 分支名 | 说明 |
|--------|------|
| `FA6.0.IS.V202502.02.016-dev` | IS 2025-02 开发分支 |
| `FA6.0.V202502.00.017-dev` | V 2025-02 开发分支 |
| `feature/linwj12786/IS6.0.V202602.02.000/202604174271_GSYL` | IS 2026-02 特性分支 |

## 十一、跨 VCS 同步

Git↔SVN 跨 VCS 同步请使用 [cross-vcs-sync.md](cross-vcs-sync.md)，SVN→SVN 同步请使用 [svn-sync.md](svn-sync.md)。

---

## 十二、版本差异常见坑点（实战沉淀）

### 坑 1：方法签名版本差异

**现象**：源分支调用的方法有 8 个参数，但 IS-dev 中同一方法已被重构为 10 个参数。

```
// 源分支 (FA6.0.IS.V202502.02.016-dev):
tiAimsOutzgService.getInvestMap(defaultAm, fundId, tradeDate,
    securityCode, marketNo, category, tzlx, tzlxNew);  // 8 params

// IS-dev:
tiAimsOutzgService.getInvestMap(defaultAm, fundId, tradeDate,
    securityCode, marketNo, assetType, assetEx2, shareholderCode,
    tzlx, tzlxNew);  // 10 params — 多了 assetEx2 + shareholderCode
```

**根因**：IS-dev 在源分支切出后重构了方法签名，新增了必填参数。

**对策**：
1. cherry-pick 后**逐方法核验参数匹配**（IDE 编译错误会报告）
2. 参考同模块现有同类 handler 的调用方式（如 `AimsOutzgDeal172.java`）
3. 缺失的参数优先从 `dealParam.getTbSecurity()` 或传空字符串兜底

### 坑 2：跨仓库编译依赖

**现象**：base 仓库代码调用了 `tvProductTrade.setAdjustshareFlag()`，但 pub 仓库只同步了字段声明，漏了 getter/setter。

```
// pub/TvProductTrade.java — 只加了字段，漏加 setter ❌
private Integer adjustshareFlag = 0;

// base/OutzgDeal193.java — 调用了 setter → 编译错误 ❌
tvProductTrade.setAdjustshareFlag(ZgZqTzConstant.INTEGER_1);
```

**根因**：public 模块（pub）和接口模块（base）是不同 git 仓库，同步时各自独立操作，缺少交叉核验。

**对策**：
1. pub 仓库同步 POJO 时，**必须检查所有新增字段是否有对应的 getter/setter**
2. 对照同文件中同类字段（如 `belongGrade`）的完整声明模式
3. 同步完成后**跨仓库扫描**新增方法的调用方，确认编译通过
4. POJO 字段完整检查清单：`声明 → clear() → toString() → parse() → getter → setter`

### 坑 3：sed `\n` 在 Git Bash 下不转义

**现象**：`sed 'a\` 命令的 `\n` 被解释为字面量 `n`，残留到源代码中。

```bash
# 期望：空行 + 注解
# 实际：
n    @XStreamAsAttribute    ← 字面量 'n' 前缀！
```

**根因**：Git Bash (MSYS2) 下的 sed 对 `\n` 转义支持不一致，`\t` 同样不工作。

**对策**：
1. **含特殊字符的行优先用 Edit 工具**，不要用 sed
2. 如果必须用 sed，换行用字面量回车（`$'...'` 语法或 CTRL-V CTRL-J）
3. 同步完成后执行 `grep -n "^n\s" *.java` 检查残留

### 坑 4：cherry-pick XML 引入噪声

**现象**：`git cherry-pick` 对 XML 文件产生大量非必要 diff（proc 描述、缩进、空行差异）。

**根因**：源分支与目标分支的 XML 格式经历了独立演化（缩进风格、proc 描述措辞）。

**对策**：
1. XML 文件**优先用策略 C（手动增量）**，不要 cherry-pick
2. 如果改动点 ≤5 处，逐处 sed/Edit 插入，每次验证
3. 如果改动点多，先 cherry-pick 看 diff 质量，产生噪声则 `git checkout HEAD -- file` 改为手动

### 坑 5：Java 注释规范

**现象**：同步新增的字段、方法、类缺少 Javadoc 注释，不符合项目规约。

**对策**：
1. 新增字段：加 `/** 字段说明 */`
2. 新增 getter/setter：加 `/** 获取/设置 xxx */` + `@param` / `@return`
3. 新增类：加 `/** 类说明 + @author + @date */`
4. 同步完成后执行 `grep -A1 "private.*adjustshareFlag\|public.*getAdjustshareFlag\|public.*setAdjustshareFlag"` 核验

### 坑 6：冲突文件内 grep 误判

**现象**：cherry-pick 冲突后用 `grep "import xxx" <冲突文件>` 检查 HEAD 是否已有某个 import，grep 命中 `=======` 区域的 incoming 文本，误判为「HEAD 已有」，结果删除了 incoming 新增的 import，导致编译错误。

```
<<<<<<< HEAD           ← HEAD 此处为空
=======
import ...Param;       ← grep 命中这里，误以为是 HEAD 的内容
import ...ServiceResult;
>>>>>>>>
```

**根因**：冲突文件 = HEAD + `=======` + incoming 三方叠加，grep 全文件无法区分来源。

**对策**：
1. 判断 HEAD 是否有某内容时，**只读** `<<<<<<<` 到 `=======` 之间的部分，不能用 grep 全文件
2. 等价指标：看 `<<<<<<< HEAD` 和 `=======` 之间是否为空 → 空 = HEAD 无此内容，必须全部接受 incoming
3. 不要用 `grep -n "Pattern" <conflicted_file>` 的结果行号判断来源，行号包含了冲突标记区

**典型翻车场景（Java import 丢失）**：

```java
// 冲突文件内容：
<<<<<<< HEAD
import ...ExistingDto;       // HEAD 已有的 import
=======
import ...ExistingDto;       // ← grep 命中这行
import ...NewParam;          // ← 和这行，以为是 HEAD 内容
import ...NewServiceResult;  // ← 实际是 incoming 新增的！
>>>>>>>>

// ❌ 错误做法：grep 全文件 → "HEAD 已有 NewParam" → 删除 incoming 的 import → 编译失败
// ✅ 正确做法：只读 <<<<<<< 到 ======= 之间 → HEAD 只有 ExistingDto →
//             NewParam 和 NewServiceResult 是 incoming 新增的 → 必须保留
```

### 坑 7：Java 跨文件 import 联动遗漏

**现象**：cherry-pick 新增了 Java 类（如新增一个 Validator 或 Deal Handler），但只同步了类文件本身，漏了其他文件中对新类的 `import` 语句。

**根因**：源提交可能包含多个文件的改动（新类 + 已有类中加 import + 调用代码），cherry-pick 冲突时容易只解决新文件冲突而忽略已有文件的 import 变更。

**对策**：
1. 同步前先用 `git diff-tree --name-only -r <commit>` 列出所有变更文件
2. 对每个变更文件逐文件确认改动是否完整合入
3. 特别关注「新增类」场景：`grep -rn "new ClassName"` 搜索所有引用点
4. 新增 Validator/Deal/Handler 等 → 检查调用方是否加了 import + 注册/调用代码

---

### 坑 8：`head -N` 截断提交列表 → 漏文件

**现象**：用 `git log --oneline <branch> | head -5` 查看提交列表，只看到 5 个提交，实际有 16 个，导致漏同步 4 个文件。

```bash
# ❌ 危险：head -5 截断，只看到 5/16 个提交
git log --oneline origin/IS6.0.V202601.01.000M1-dev --author="xuty31089" | head -5

# ✅ 正确：先统计总数，再决定是否截断
git log --oneline origin/IS6.0.V202601.01.000M1-dev --author="xuty31089" | wc -l
# → 16 个提交，必须全部列出
```

**根因**：`head -N` 是管道末端截断，上游命令（git log）已完成但输出被丢弃。后续操作只基于截断结果，天然漏文件。

**对策**：
1. **永远先用 `wc -l` 统计总数**，再决定输出策略
2. 提交数 > 20 时先展示总数 + 最近 20 条摘要，再逐批展开
3. 提交数 ≤ 20 时**全部展示**，不截断
4. **铁律**：Phase 2 搜索提交时，`git log --oneline` 禁止带 `| head -N`。提交数 ≤ 20 直接展示全部，> 20 显示总数后再逐批展示

### 坑 9：多段式 XML 文件漏同步 — 同一文件多个独立段落

**现象**：增量提取 XML 改动时只关注了复杂的 ExtTable/InnerTable/Pipe/DealData 段落，漏了文件顶部的简单 `<Table Name="TI_HtITSwapGZ" Desc="">` 定义段落。同一文件有 2 个独立段落，只同步了 1 个。

```
HengTaiInterface_Imp.xml 结构：
  ┌─ 段落 1: Simple Table 定义（~200 行）         ← 容易被忽略！
  │   <Table Name="TI_HtITSwapGZ" Desc="">
  │     <Field Name="key_field" Size="64"/>
  │   </Table>
  │
  └─ 段落 2: ExtTable/InnerTable/Pipe/DealData     ← 主要关注区
      <ExtTable Name="TI_HtITSwapGZ">
        ...
      </ExtTable>
```

**根因**：增量提取时只按关键词（如 `itswapgz`）搜索文件，发现一处匹配后没有继续搜索。多段式文件往往有同名表在不同段落出现，必须全部覆盖。

**对策**：
1. 增量提取前先用 `grep -c <keyword> <file>` 统计目标关键词在源文件中的出现次数
2. 提取后也统计工作树文件的出现次数，**必须与源文件一致**
3. 对于数据库导入 XML，典型的多段落包括：
   - 简单 Table 定义（`<Table Name="TI_xxx">`）
   - ExtTable 映射
   - InnerTable 定义
   - Pipe 管道
   - DealData 处理函数
4. **铁律**：增量提取完成后 `grep -ci <keyword> <src> <wt>` 对比，次数必须一致。不一致 = 有遗漏。

### 坑 10：Proc ID 目标分支已被占用 → 需重编号

**现象**：从源分支提取的 Proc（如 `IMP_TIHtITSwapGZ`）引用的 Pipe ID（如 `P006030`、`P006031`）在目标分支 IS-dev 已被其他模块（转贴现）占用。直接复制会导致运行时冲突。

**根因**：多分支并行开发，Pipe ID 是全局线性分配，不同分支可能将同一编号分配给不同功能。

**对策**：
1. 提取 Proc 后，**检查所有引用的 Pipe ID / Sequence / Proc ID 是否已在目标文件存在**
2. 用 `grep "P006030\|P006031" <file>` 确认未被占用
3. 若已被占用 → 重新编号（如 P006030→P006041、P006031→P006042），并同时更新所有引用处
4. 重编号时注意：Pipe ID 可能同时出现在 ImpTable、InnerMethod、Param 等多处

### 坑 11：源提交 diff 之外禁止"顺带"改动

**现象**：同步一个文件时，只看了源提交「改了哪些文件」，没逐行看清「具体 diff 是什么」，凭记忆/业务联想多做动作。典型案例：源提交对 D298 文件**只追加 3 个新 Proc**（纯 insert，无 delete），却误以为还要「删除 settle_date」，把目标分支独有字段删了 5 处。用户事后指出「远程版本只有新增的 3 个，不需要删除」。

**根因**：没有以 `git show <源提交> -- <文件>` 的**精确 diff 为准**。diff 之外的动作（尤其「删除字段/方法」这类破坏性动作）凭猜测执行。

**对策**：
1. 同步一个文件前，**必须先看该文件的源提交 diff**：`git show <源提交> -- <文件>`
2. **只做 diff 里出现的改动**：diff 是 insert → 只 insert；diff 是 delete → 才 delete；diff 是 modify → 才 modify
3. **删除类动作必须回溯到 diff 里的 `-` 行**：如果 diff 里没有 `- settle_date`，就绝不删 settle_date，哪怕"感觉它不该在"
4. 目标分支独有字段（如 IS-dev 中原证券需求加的 `settle_date`、`clearing_source`）一律保留，除非源 diff 明确删除它

> **铁律**：diff 驱动，禁止联想。每个改动动作都能在源 diff 里找到对应行，找不到就是多余改动。

### 坑 12：Java 方法增量插入 — 边界与签名数量验证

**现象**：手动合入 Java 方法时，锚点定位错误，把相邻方法 `impHtCarbonTradeSecurities` 的签名行也一起复制进来，插到目标方法 `impairITSwapGZ` 前，造成重复方法签名 → 编译失败。用户事后删掉多余的方法签名行才通过。

**根因**：按"目标方法名"搜索定位插入点，但源文件里目标方法和相邻方法靠得近，复制时把相邻方法的 `@Override` / `public ServiceResult xxx(BaseDTO param) {` 也带进来。

**对策**：
1. 复制 Java 方法时，以**完整方法体**为单位（`@Override` → 方法签名 → `{` → 方法体 → `}`），不要只截取签名行
2. 插入前确认目标文件中**目标方法名尚未出现**（`grep -c "目标方法名" 目标文件` 应为 0，除非是重载）
3. 插入后验证：**新增方法签名数 = 源 diff 新增的方法签名数**，一个不多一个不少
   ```bash
   # 源文件目标方法出现次数
   git show <源提交>:<文件> | grep -c "public ServiceResult impairITSwapGZ"
   # 目标文件（插入后）目标方法出现次数 → 必须相等
   grep -c "public ServiceResult impairITSwapGZ" <目标文件>
   ```
4. 检查相邻方法边界：插入的新方法前后不能残留其他方法的签名/半截代码

### 坑 13：XML 增量插入 — 缩进风格对齐

**现象**：向 XML 文件增量插入 Proc/Param 时，缩进（Tab vs 空格、缩进宽度）、空行、换行符没沿用目标文件已有风格，导致 diff 里出现大量与业务无关的格式差异，且风格不统一。

**根因**：插入的片段从源分支原样复制，源分支和目标分支的缩进风格（Tab/空格、行尾换行符）可能不同。

**对策**：
1. **以目标文件已有同级节点为缩进模板**：插入前先读目标文件里相邻同级的 `<Proc>` / `<Param>` / `<Content>` 的实际缩进（是 Tab 还是空格、几个字符），照抄
2. **换行符统一**：Windows 下 FA6 XML 通常是 `\r\n`，插入片段如果来自 Linux 分支可能带 `\n`，必须统一
   ```python
   # 写回前检查目标文件的换行符，插入片段匹配
   assert b'\r\n' in data, '目标文件应使用 CRLF'
   ```
3. **空行控制**：源 diff 新增几个空行就几个，不要多插空行（本次 D298 文件末尾多了一个空行，就是插入时带进来的）
4. 插入后 `git diff --stat` 确认：除业务改动外，没有大片纯格式重排

> **铁律**：插入的代码块要和目标文件"看起来像一家人"——缩进、换行符、空行风格完全一致。

---

## 十三、同步后编译验证清单

同步完成后逐项核验，避免返工：

- [ ] 各仓库 `git status` 无残留冲突标记
- [ ] 新增 Java 字段：声明 → clear() → toString() → parse() → getter → setter 六点齐全
- [ ] 新增 XML 字段：Param → SELECT → VALUES → 批量 Param → InnerMethod 五点齐全
- [ ] SQL 逗号：新增字段前一个字段补逗号，新字段本身在末尾无逗号
- [ ] 跨仓库方法调用参数匹配（IDE 或 `javac` 编译通过）
- [ ] 源分支独有改动完整合入，目标分支独有字段/逻辑完整保留
- [ ] `grep -rn "^n\s" *.java` 无 sed 残留
- [ ] `grep -rn "<<<<<<" *.xml *.java` 无未解决冲突
- [ ] **冲突文件内不 grep 全文件判 HEAD**：判断 HEAD 是否已有某内容时，只读 `<<<<<<<` 到 `=======` 区间，不能用 grep 全文件（见坑 6）
- [ ] **新增 Java 类 → 调用方 import 补齐**：新增 Validator/Deal/Handler 类时，确认所有调用方文件都加了 import + 注册/调用代码（见坑 7）
- [ ] **目标分支独有逻辑保留**：对比 sync 前后目标文件 diff，确认 IS-dev 独有的字段/条件分支（如 `assetEx1 == 13` 过滤、`is_inclearing` 字段等）未被 cherry-pick 覆盖
- [ ] **提交全覆盖验证通过**：执行 §十四 脚本，矩阵中 🚨 项全部清零
- [ ] **diff 驱动，无多余改动**：每个改动动作都能在源提交 `git show` diff 里找到对应行，无 diff 之外的删除/修改（见坑 11）
- [ ] **Java 方法签名数量核对**：新增方法签名数 = 源 diff 新增数，无重复签名/半截方法（见坑 12）
- [ ] **XML 缩进/换行/空行对齐**：插入片段与目标文件同级节点缩进一致，无多余空行，CRLF 统一（见坑 13）

---

## 十四、提交全覆盖验证脚本（Phase 3a 强制步骤）

### 14.1 概述

同步执行完成后（Phase 4 结束），必须运行本脚本生成覆盖矩阵。脚本回答三个问题：

1. 源提交改了哪些文件？（去重清单）
2. 每个文件在目标分支是否已同步？（逐一判定 + 闭环说明）
3. 有没有遗漏？（🚨 项必须全部清零）

**不可跳过。不可凭感觉。"感觉应该覆盖了" = 还没做完。**

### 14.2 Python 脚本

```python
"""
commit-coverage-check.py — Phase 3a 提交全覆盖验证
用法: python commit-coverage-check.py <仓库路径> <源分支> <提交列表文件>
提交列表文件: 每行一个 commit hash（完整 hash）
输出: 覆盖矩阵 + 汇总统计
"""
import subprocess, sys, os

def git(workdir, *args):
    """在指定工作目录执行 git 命令"""
    return subprocess.check_output(
        ['git', '-C', workdir] + list(args),
        encoding='utf-8', errors='replace', stderr=subprocess.STDOUT
    )

def diff_tree_files(workdir, commit):
    """获取一个提交的文件清单"""
    out = git(workdir, 'diff-tree', '--name-only', '-r', commit)
    return [f.strip() for f in out.strip().split('\n') if f.strip()]

def main():
    workdir = sys.argv[1]
    src_branch = sys.argv[2]
    commits_file = sys.argv[3]

    # 读取提交列表
    with open(commits_file, 'r', encoding='utf-8') as f:
        commits = [line.strip().split()[0] for line in f if line.strip()]

    # Step 1 — 收集源提交文件清单（去重，保留每个文件对应的提交列表）
    src_files = {}  # file → [commit[:10], ...]
    commit_info = {}  # commit[:10] → subject
    for c in commits:
        short = c[:10]
        # 获取提交标题
        try:
            subj = git(workdir, 'log', '-1', '--format=%s', src_branch, c).strip()
            commit_info[short] = subj[:60]
        except:
            commit_info[short] = '(unknown)'
        
        for f in diff_tree_files(workdir, f'{src_branch}:{c}'):
            # ⚠️ 关键：用 git cat-file 读源分支的树对象，而非当前 HEAD
            pass
    
    # 修正：用 git show 获取每个提交的文件
    for c in commits:
        short = c[:10]
        try:
            # 从源分支读提交的文件列表
            files = git(workdir, 'diff-tree', '--name-only', '-r', c).strip().split('\n')
            files = [f.strip() for f in files if f.strip()]
        except:
            # 如果 commit 不在本地，尝试从 origin/源分支获取
            try:
                files = git(workdir, 'diff-tree', '--name-only', '-r', src_branch, c).strip().split('\n')
                files = [f.strip() for f in files if f.strip()]
            except:
                print(f'⚠️  无法读取提交 {short}')
                continue
        
        for f in files:
            if f not in src_files:
                src_files[f] = []
            src_files[f].append(short)

    print(f'\n═══ 源提交文件清单（去重后 {len(src_files)} 个）═══\n')

    # Step 2 — 检查目标分支覆盖状态
    categories = {'synced': [], 'exists_same': [], 'exists_diff': [], 'missed': [], 'unrelated': []}
    
    # 获取工作树所有有改动的文件（相对于 HEAD）
    try:
        changed = set(git(workdir, 'diff', '--name-only', 'HEAD').strip().split('\n'))
        changed.discard('')
    except:
        changed = set()
    
    # 获取已暂存的文件
    try:
        staged = set(git(workdir, 'diff', '--name-only', '--cached', 'HEAD').strip().split('\n'))
        staged.discard('')
    except:
        staged = set()
    
    modified = changed | staged
    
    for f in sorted(src_files):
        commits_str = ','.join(src_files[f])
        
        if f in modified:
            status = '✅ 已同步'
            categories['synced'].append(f)
        else:
            # 检查目标分支 HEAD 是否已有此文件
            head_file = os.path.join(workdir, f)
            if os.path.exists(head_file):
                # 内容比较：源 vs 目标
                # 取源分支最近一次提交的该文件版本
                latest_commit = src_files[f][-1]
                try:
                    src_content = git(workdir, 'cat-file', '-p', f'{latest_commit}:{f}')
                    with open(head_file, 'r', encoding='utf-8', errors='replace') as fh:
                        target_content = fh.read()
                    if src_content.strip() == target_content.strip():
                        status = '⏭️ 已存在（内容一致）'
                        categories['exists_same'].append(f)
                    else:
                        status = '🚨 已存在但内容不一致'
                        categories['exists_diff'].append(f)
                except:
                    status = '⚠️ 无法比较（文件不存在于该提交）'
                    categories['unrelated'].append(f)
            else:
                status = '🚨 遗漏'
                categories['missed'].append(f)
        
        print(f'  {status}  {f}  [{commits_str}]')

    # Step 3 — 汇总
    total = len(src_files)
    synced = len(categories['synced'])
    exists_same = len(categories['exists_same'])
    exists_diff = len(categories['exists_diff'])
    missed = len(categories['missed'])
    unrelated = len(categories['unrelated'])

    print(f'\n{"═"*60}')
    print(f'汇总: 源 {len(commits)} 个提交 → {total} 个文件（去重）')
    print(f'├─ ✅ 已同步:        {synced:3d} 个')
    print(f'├─ ⏭️ 已存在无需改:    {exists_same:3d} 个')
    print(f'├─ 🚨 内容不一致:     {exists_diff:3d} 个')
    print(f'├─ ⚠️ 无法判定:       {unrelated:3d} 个')
    print(f'└─ 🚨 遗漏:           {missed:3d} 个')
    print(f'{"═"*60}')
    
    if missed > 0:
        print(f'\n🚨 遗漏文件清单（必须补提！）:')
        for f in categories['missed']:
            print(f'  - {f}')
    
    if exists_diff > 0:
        print(f'\n🚨 内容不一致文件（需手动对比）:')
        for f in categories['exists_diff']:
            print(f'  - {f}')
    
    if missed == 0 and exists_diff == 0:
        print(f'\n✅ 全覆盖通过 — 所有文件已同步，无遗漏。')
        return 0
    else:
        print(f'\n🚨 未通过 — 存在 {missed} 个遗漏 + {exists_diff} 个差异。必须全部清零！')
        return 1


if __name__ == '__main__':
    sys.exit(main())
```

### 14.3 使用方式

```bash
# 1. 将源提交列表写入文件（每行一个 commit hash）
git log origin/IS6.0.V202601.01.000M1-dev --author="xuty31089" --format="%H" > /tmp/src_commits.txt

# 2. 运行覆盖检查（在同步完成后）
python commit-coverage-check.py E:/projects/fa6isgit/base origin/IS6.0.V202601.01.000M1-dev /tmp/src_commits.txt

# 3. 检查输出：
#    ├─ 如果 🚨 遗漏 = 0 且 🚨 内容不一致 = 0 → ✅ 可以进入 Phase 5
#    └─ 如果 🚨 > 0 → 先补提遗漏文件，重新覆盖检查，直到全部清零
```

### 14.4 闭环规则（不可跳过）

| 状态 | 含义 | 下一步 |
|------|------|--------|
| ✅ 已同步 | 工作树有改动，已覆盖 | 无需操作 |
| ⏭️ 已存在（内容一致） | 目标分支 HEAD 已包含，且内容与源一致 | 确认原因（已通过其他提交同步 / 不需要改）→ 记录到汇总 |
| 🚨 已存在但内容不一致 | 文件存在但内容不同 | **必须**人工对比 diff → 补提或确认无需同步 |
| 🚨 遗漏 | 目标分支无此文件 | **必须**补提 → 重新运行本脚本直到此项为 0 |

**每个文件都必须有归宿。汇总中的每个 ⏭️ 都要有简短说明（如 "REITs 无关" / "IS-dev 已有"）。**

---

## 十五、Phase 3a 执行时机与检查点

```
Phase 3 (提交确认) 结束 → 用户确认要同步的提交列表
                         ↓
Phase 4 (执行同步)      → 逐仓库 cherry-pick / 手动增量
                         ↓
★★★ Phase 3a (全覆盖验证) ← 在这里！同步执行完成后、提交前
                         ↓
                      🚨 项是否全部清零？
                      ├─ 是 → 进入 Phase 5 (提交信息确认)
                      └─ 否 → 补提遗漏 → 重新 Phase 3a
```

**反例回顾**（2026-08 衡泰 ITSWAP 同步）：
- 源 16 个提交 → 28 个文件（去重后 22 个）
- 实际同步 20 个文件，遗漏 1 个（D298 xml），内容不一致 1 个（Sequence_P006 缺 seq）
- 如果当时跑了覆盖矩阵，遗漏会在提交前发现
- **事后补提 1 个文件比事后排查 1 周好**
