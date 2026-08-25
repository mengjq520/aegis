# 跨 VCS 同步（Git ↔ SVN）

## 策略总览

**patch-remap 优先 → 失败降级 file-copy**

优先用 patch-remap 的理由：保留 diff 粒度，提交记录可审计（git show / svn log 能看清实际改了什么）。

降级条件：patch apply 失败（行号偏移、编码异常、路径不匹配）时自动切换 file-copy。

---

## 一、Git → SVN

### 方式 1（优先）：patch-remap

```bash
# 1. 从 Git 生成 patch
git diff <commit>~..<commit> > p.patch

# 2. Python 逐行替换文件头路径
```

```python
# remap_git_to_svn.py
import re

patch_path = 'p.patch'
data = open(patch_path, 'rb').read()

# gb18030 解码
text = data.decode('gb18030')

# 路径映射：Git 路径 → SVN 中文子系统路径
# 例：base/A003_ExchangeRate/... → A基础数据/A003_ExchangeRate/...
MAPPINGS = {
    ('base/',         'A基础数据/'),
    ('investment/',   'D估值核算/'),
    ('management/',   'E财务会计/'),
    ('report/',       'F报表/'),
    ('pub/',          'S公共库/'),
    ('db-tools/U000ARES/', 'U数据库/U000ARES/'),
}

# 替换 --- 和 +++ 行中的路径
for old, new in MAPPINGS:
    text = text.replace(f'--- a/{old}', f'--- {new}')
    text = text.replace(f'+++ b/{old}', f'+++ {new}')

# 写回
open(patch_path, 'wb').write(text.encode('gb18030'))
```

```bash
# 3. 应用到 SVN 工作副本
svn patch p.patch <svn_wc>

# 4. 若 svn patch 失败 → 降级方式 2
```

### 方式 2（降级）：file-copy

```bash
# 1. 获取变更文件列表
git diff-tree --name-only -r <commit>

# 2. 对每个文件执行路径映射和拷贝
# 路径映射规则见 §三
```

```python
# 获取变更文件列表
files = subprocess.check_output(
    ['git', 'diff-tree', '--name-only', '-r', commit],
    cwd=git_repo, text=True
).strip().split('\n')

for git_path in files:
    # 路径映射
    svn_path = map_git_to_svn(git_path)
    if not svn_path:
        continue

    # 读取 Git 文件内容
    content = subprocess.check_output(
        ['git', 'show', f'{commit}:{git_path}'],
        cwd=git_repo
    )

    # 写入 SVN 工作副本
    dest = os.path.join(svn_wc, svn_path)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    open(dest, 'wb').write(content)
```

⚠️ 提交后 svn log 看不到 diff 细节（整个文件被替换）。

---

## 二、SVN → Git

### 方式 1（优先）：patch-remap

```bash
# 1. 生成 patch
svn diff -c <rev> <svn_wc> > p.patch

# 2. Python 替换文件头：SVN 中文路径 → Git 路径
```

```python
# remap_svn_to_git.py
data = open('p.patch', 'rb').read()
text = data.decode('gb18030')

# SVN 中文子系统路径 → Git 路径
MAPPINGS = {
    ('A基础数据/', 'base/'),
    ('D估值核算/', 'investment/'),
    ('E财务会计/', 'management/'),
    ('F报表/',   'report/'),
    ('G估值运营/', 'management/'),   # 需按模块码搜索确认
    ('P接口管理/', 'base/'),
    ('S公共库/', 'pub/'),
    ('U数据库/U000ARES/', 'db-tools/U000ARES/'),
}

for old, new in MAPPINGS:
    text = text.replace(f'--- {old}', f'--- a/{new}')
    text = text.replace(f'+++ {old}', f'+++ b/{new}')

open('p.patch', 'wb').write(text.encode('gb18030'))
```

```bash
# 3. 干跑验证
git apply --check p.patch

# 4. 实际应用
git apply p.patch

# 5. 若 git apply 失败 → 降级方式 2
```

### 方式 2（降级）：file-copy

```bash
# 1. 获取变更文件列表
svn log -v -c <rev>

# 2. 对每个文件：SVN 路径 → Git 路径映射 → 拷贝
```

```python
for svn_path in changed_files:
    git_path = map_svn_to_git(svn_path)
    if not git_path:
        continue

    # 新增文件
    if is_added:
        content = subprocess.check_output(['svn', 'cat', f'{svn_url}@{rev}'])
        dest = os.path.join(git_repo, git_path)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        open(dest, 'wb').write(content)
        subprocess.run(['git', 'add', git_path], cwd=git_repo)

    # 修改文件
    elif is_modified:
        content = subprocess.check_output(['svn', 'cat', f'{svn_url}@{rev}'])
        dest = os.path.join(git_repo, git_path)
        open(dest, 'wb').write(content)

    # 删除文件
    elif is_deleted:
        subprocess.run(['git', 'rm', git_path], cwd=git_repo)
```

⚠️ 整个文件被标记为变更，diff 粒度丢失。

---

## 三、路径映射规则

按模块前缀码（D200/D240/A003 等 4 位字符）匹配：

| SVN 子系统 | Git 仓库 | 匹配方式 |
|-----------|---------|---------|
| `A基础数据/*/` | `base/` | 前缀码 → `base/` |
| `D估值核算/*/` | `investment/` | 前缀码 → `investment/` |
| `E财务会计/*/` | `management/` | 前缀码 → `management/` |
| `F报表/*/` | `report/` | 前缀码 → `report/` |
| `G估值运营/*/` | `management/` 或 `report/` | 前缀码搜索确认 |
| `P接口管理/*/` | `base/` 或 `pub/` | 前缀码搜索确认 |
| `S公共库/*/` | `pub/` | 前缀码 → `pub/` |
| `U数据库/U000ARES/` | `db-tools/U000ARES/` | 固定映射 |

> 映射不总是 1:1。G/P 子系统需按模块前缀码在 Git 仓库中搜索对应模块目录。

### 路径映射函数模板

```python
def map_svn_to_git(svn_path):
    """SVN 中文路径 → Git 路径"""
    # U数据库/U000ARES/xxx → db-tools/U000ARES/xxx
    if svn_path.startswith('U数据库/U000ARES/'):
        return svn_path.replace('U数据库/U000ARES/', 'db-tools/U000ARES/')

    # 提取模块前缀码（4位）
    parts = svn_path.split('/')
    if len(parts) < 2:
        return None
    prefix = parts[1][:4]  # 如 D200

    # 在对应 Git 仓库中搜索模块目录
    subsystem = SUBSYSTEM_MAP.get(parts[0])  # A基础数据 → base/
    if not subsystem:
        return None

    for root, dirs, _ in os.walk(os.path.join(GIT_ROOT, subsystem)):
        for d in dirs:
            if d.startswith(prefix):
                # 找到对应模块目录，拼接相对路径
                rel = '/'.join(parts[2:])
                return os.path.join(subsystem, d, rel)

    return None
```

---

## 四、限制与注意事项

| 限制 | 说明 |
|------|------|
| **元数据丢失** | 跨 VCS 同步不保留原始提交元数据（作者、时间戳丢失） |
| **推荐优先级** | 同 VCS 内同步 > 跨 VCS 同步，跨 VCS 仅作应急方案 |
| **必须校验** | 跨 VCS 后必须完整语法校验（Phase 7） |
| **编码处理** | 中文路径 patch 文件用 Python rb/wb 处理，编码 gb18030 |
| **SVN commit 即推送** | 没有 git push 的两阶段 → 确认门控在 commit 前合并 |
| **patch 失败处理** | 自动降级 file-copy，并提示用户 diff 粒度已丢失 |
