# 建图步骤

所有脚本都从本技能的 scripts 目录按绝对路径调用，工作目录保持不变。下文 ROOT 为实际扫描根，Python 脚本使用 `graphify-out/.graphify_python` 记录的解释器，文件名均相对 graphify-out。

## 1–2 准备和检测

1. 用 Bash 运行 [resolve_python.sh](../scripts/resolve_python.sh) 并传 ROOT，确认解释器可导入 graphify。运行 [detect_files.py](../scripts/detect_files.py) 并传 ROOT。只展示规模摘要和跳过的敏感文件数，隐藏其名称。
2. 读取 `.graphify_detect.json`。没有支持的文件则结束。超过 200 万词或 500 个文件时告警，排除 graphify-out 后列出文件数最多的五个一级子目录，让用户选择范围。若全部在根目录，提示可跳过聚类并继续。
3. 有音视频才按 [转写说明](transcribe.md) 处理，随后将转写稿作为文档。

## 3 提取

- 3A 运行 [extract_ast.py](../scripts/extract_ast.py) 并传 ROOT。无代码时也生成空 AST。
- 3B 有文档、论文、图片或转写稿时可与 3A 并行执行 [语义提取](semantic.md)。纯代码只运行 [init_empty_semantic.py](../scripts/init_empty_semantic.py)。
- 3C 两项就绪后运行 [merge_extraction.py](../scripts/merge_extraction.py)。增量模式先回到 [增量合并](update.md)，合并后再执行第 4 步。

## 4–5 构建与命名

以下三个脚本的首个参数均为 ROOT。原请求带 `--directed` 时，三个命令都追加该参数。

1. 运行 [build_graph.py](../scripts/build_graph.py)。空图、拒绝缩容或其他错误报 BUILD_FAILED，停止后续步骤，保留已有有效图谱。
2. 运行 [graph_health_check.py](../scripts/graph_health_check.py)。保留 GRAPH HEALTH WARNING 至最终报告，诊断告警不阻断构建。
3. 读取 `.graphify_analysis.json` 和节点标签，按社区内容起 2 至 5 个词的名称。把社区 ID 到名称的映射写入 `.graphify_labels.json`，将该文件的路径作为 [apply_labels.py](../scripts/apply_labels.py) 的第二个参数，重新生成报告。

## 6–9 导出和收尾

超过 5,000 个节点先提示再生成 HTML。按 [渲染和导出](render.md) 处理显式参数，Wiki 在清理前生成。导出成功后运行 [finalize_run.py](../scripts/finalize_run.py) 并传 ROOT，保存清单、更新成本并清理中间文件。

列出实际生成的文件绝对路径。摘录 GRAPH_REPORT.md 中的 God Nodes、Surprising Connections、Suggested Questions，选一个跨社区问题供后续探索。追问走 [只读检索](../../graph-query/SKILL.md)。
