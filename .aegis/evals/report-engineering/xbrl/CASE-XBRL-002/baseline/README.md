# Baseline — CASE-XBRL-002

## 恢复命令

```bash
cd /Users/mengjq/2.MyProject/gitlab/hundsun/xbrl6.0/XBRL-BUSAREA
git checkout 4a199b4848c6724d1857824a0fcb3f9155dc3cae
```

`4a199b4848` = `be9ecd4dc0`（T202606012306-1 首笔 feature commit）的父提交。

## Golden 对比

```bash
git checkout 8344d01e4b1f0ee36ac4cd035c9a95a4da2f4205
```

## 注意

develop 分支在 feature 周期内并入其他任务；Case 使用 **feature-scoped patch**（见 `expected/code-diff/actual.patch`），非全量 `before..after` diff。
