---
name: svn-query
description: 按业务疑点只读查阅 SVN 原件及修订号。
---

# svn-query

从 [索引](references/svn-index.md) 定位 SVN_DOCS_ROOT 下的子路径，使用 svn info 和 svn cat 核实原文。引用相对路径与修订号，区分文档事实、推断和未知，不修改仓库或工作副本；更新本地副本需明确授权。

调用前按需读取 [参数与结果契约](references/contract.md)。脚本路径相对本技能目录。
