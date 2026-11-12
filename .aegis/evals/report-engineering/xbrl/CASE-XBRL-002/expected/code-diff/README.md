# Golden Code Diff

`actual.patch` = feature-scoped diff，仅含 T202606012306 相关文件变更。

生成命令：

```bash
cd /Users/mengjq/2.MyProject/gitlab/hundsun/xbrl6.0/XBRL-BUSAREA
# 文件列表来自 be9ecd4dc0, 35bad9e5bf, 8344d01e4b, 92b0fca059, 1d50628203, bcc9a4db80
git diff 4a199b4848..8344d01e4b -- <feature-files> > actual.patch
```

约 1919 行；主要模块：`xbrl-xbrl-service`、`xbrl-report-service`。
