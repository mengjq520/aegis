# 语义提取

只处理文档、论文、图片和转写稿。沿用 [建图步骤](build.md) 中的解释器和 ROOT。保留原请求的 `--mode deep`。

已有 GEMINI_API_KEY 或 GOOGLE_API_KEY 时，按当前授权使用 `graphify.llm.extract_corpus_parallel(files, backend="gemini")`，将结果保存为 `.graphify_semantic.json` 后返回 3C。可用 GRAPHIFY_GEMINI_MODEL 或 CLI 的 `--model` 覆盖模型。无密钥时提示一次可选集成，继续由宿主提取。

## 宿主提取

1. 运行 [check_semantic_cache.py](../scripts/check_semantic_cache.py) 并传 ROOT。只处理 `.graphify_uncached.txt` 中的文件。确保参与合并的分块和新增结果均来自本轮。全部命中缓存时直接执行第 5 步。
2. 同目录文件优先分在一组，每组 20 至 25 个文件，每张图片独立一组。按分组数和并发上限估算批次，每批约 45 秒，明确说明是估算。
3. 按 [提取规范](extraction-spec.md) 替换 FILE_LIST、CHUNK_NUM、TOTAL_CHUNKS、DEEP_MODE、CHUNK_PATH。分块路径为工作目录下 `graphify-out/.graphify_chunk_NN.json` 的绝对路径。并行派给可写的 general-purpose，无法委派时由宿主按同一规范完成。
4. 逐块核对文件、JSON、nodes 和 edges，从真实 usage 回填 token 用量。缺失或无效的块告警并排除，超过半数失败则停止。运行 [merge_semantic_chunks.py](../scripts/merge_semantic_chunks.py)，再运行 [save_semantic_cache.py](../scripts/save_semantic_cache.py) 并传 ROOT。
5. 运行 [merge_semantic_cache_and_new.py](../scripts/merge_semantic_cache_and_new.py)，核实 `.graphify_semantic.json` 后返回 3C。
