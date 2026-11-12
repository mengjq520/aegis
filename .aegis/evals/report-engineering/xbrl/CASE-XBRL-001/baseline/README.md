# Baseline 说明

## 类型

Git Commit 引用（非源代码快照拷贝）

## before_commit

```
fc36db9aaae37c03b3644c2310461c2bbc31d4cf
```

代表 **T202608240450-1 开发前** 系统状态。

## after_commit

```
5dbab97f70e5bf11cb0f70482acc114e898badf2
```

## 恢复

```bash
cd /Users/mengjq/2.MyProject/gitlab/hundsun/xbrl6.0/XBRL-BUSAREA/xbrl-report
git checkout fc36db9aaae37c03b3644c2310461c2bbc31d4cf
```

## 子目录

- `code/` — 代码 baseline 指向上述 commit，不拷贝源码
- `config/` — 本 Case 无配置变更，目录占位
