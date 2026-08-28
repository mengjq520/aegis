# SVN → SVN 版本同步流程

## 一、前置确认

| 项目 | 说明 | 示例 |
|------|------|------|
| 源版本路径 | SVN 分支/发布目录 | `E:\projects\fa6svn\FA6.0\branches\202303\202303A.55.XXX\Sources\` |
| 目标版本路径 | 目标 SVN 目录 | `E:\projects\fa6svn\FA6.0\Release\Sources\` |
| 过滤关键字 | 提交说明中的唯一标识 | `202605083001` 或 `T202605083767-8` |
| 提交人 | 作者域账号 | `xuty31089` |

## 二、查找提交

### 2.1 搜索日志

```bash
# SVN 1.8+ 推荐方式
svn log --search "<关键字>" --limit 20 <目标路径>

# SVN 1.7 及以下备选
svn log --limit 50 <目标路径> | grep "<关键字>"

# 按提交人搜索
svn log --search "<域账号>" --limit 20 <目标路径>
```

### 2.2 查看改动范围

```bash
# 查看某个版本的改动文件列表
svn log -v -c <rev>

# 查看 diff
svn diff -c <rev> <目标路径>
```

## 三、同步方式

### 方式 1：svn merge（推荐，有 mergeinfo 追踪）

```bash
# 应用单个版本的改动
svn merge -c <rev> <源路径> <目标工作副本>

# 检查合并结果
svn status
svn diff

# 解决冲突
svn resolve --accept working <冲突文件>

# 提交
svn commit -m "<提交信息>"
```

### 方式 2：svn diff + patch（无 mergeinfo 时）

```bash
# 生成 patch
svn diff -c <rev> <源路径> > changes.patch

# 应用 patch
svn patch changes.patch <目标工作副本>

# 提交
svn commit -m "<提交信息>"
```

## 四、冲突解决

```bash
# 查看冲突状态
svn status | grep "^C"

# 接受本地版本
svn resolve --accept mine-full <文件>

# 接受远程版本
svn resolve --accept theirs-full <文件>

# 手动合并后标记已解决
svn resolve --accept working <文件>
```

## 五、中文路径处理

```python
# SVN 中文目录名在 bash 下可能编码异常
# 统一用 Python subprocess 调用 svn 命令
import subprocess

result = subprocess.run(
    ['svn', 'log', '--search', keyword, '--limit', '10', svn_path],
    capture_output=True, text=True,
    encoding='gbk'  # Windows 中文环境
)
```

## 六、SVN 两种目录布局

| 布局 | 路径模式 | 示例 |
|------|---------|------|
| **分支布局** | `branches/<年份>/<版本>/` | `branches/202303/202303A.55.XXX/Sources/` |
| **发布布局** | `Release/<版本>/` | `Release/202204.48.064/` |

### 分支布局结构

```
branches/<年份>/<版本>/Sources/
├── A基础数据/
│   ├── A003_ExchangeRate/
│   └── ...
├── D估值核算/
│   ├── D200股票业务/
│   └── ...
├── G估值运营/
├── P接口管理/
├── S公共库/
└── U数据库/
    └── U000ARES/
```

## 七、SVN 特有注意事项

| 项目 | 说明 |
|------|------|
| **commit 即推送** | SVN 没有 git push 的两阶段，commit 直接推送到中央仓库 |
| **确认门控** | 推送确认在 commit 前合并，没有独立的 push 确认 |
| **mergeinfo** | `svn merge` 会记录合并信息到 `svn:mergeinfo` 属性，推荐优先使用 |
| **中文编码** | 路径和日志输出用 `encoding='gbk'` |
| **文件属性** | 注意 `svn:mergeinfo`、`svn:eol-style` 等属性不被意外修改 |
