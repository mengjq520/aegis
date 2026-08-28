# 搜索条件速查表

## 一、关键字 → Git 命令

| 条件类型 | 示例 | 命令 |
|---------|------|------|
| 需求编号 | `202603243313` | `git log <源分支> --oneline --grep="需求编号：202603243313"` |
| 任务编号 | `T202604173811-3` | `git log <源分支> --oneline --grep="任务编号：T202604173811-3"` |
| 修改单编号 | `T202606301120` | `git log <源分支> --oneline --grep="修改单编号：T202606301120"` |
| 缺陷编号 | `ISVI-2140` | `git log <源分支> --oneline --grep="ISVI-2140"` |
| 提交人 | `xuty31089` | `git log <源分支> --oneline --author="xuty31089"` |
| 提交 ID | `a1b2c3d` | `git show a1b2c3d` |
| 自由文本 | `信托结算` | `git log <源分支> --oneline --grep="信托结算"` |

## 二、多条件组合

```bash
# 提交人 + 关键字
git log <源分支> --oneline --author="xuty31089" --grep="202603243313"

# 提交人 + 多个关键字
git log <源分支> --oneline --author="xuty31089" --grep="ISVI-2140"
```

## 三、搜索约束

| 规则 | 说明 |
|------|------|
| 只搜源分支 | 不加 `--all`，不加 `--all`，不加 `--all` |
| 不加日期范围 | 除非用户明确限定 |
| 不泛化关键字 | 用户给什么搜什么 |
| 不搜其他 VCS | 用户说 Git 就不搜 SVN，反之亦然 |

## 四、多仓库批量搜索

```bash
# 逐仓库搜索，空仓库跳过
for repo in base investment pub; do
  cd /e/projects/fa6git/$repo 2>/dev/null || continue
  result=$(git log <源分支> --oneline --author="xuty31089" --grep="202603243313" 2>&1)
  if [ -n "$result" ]; then
    echo "=== $repo ==="
    echo "$result"
  fi
done
```

## 五、未找到时的处理

```
在 <仓库> 的 <源分支> 上未找到匹配提交。

[1] 换关键字重搜
[2] 检查 git fetch <remote> 是否遗漏
[3] 手动指定 commit ID
```
