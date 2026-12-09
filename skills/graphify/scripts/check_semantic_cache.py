#!/usr/bin/env python3
"""检查哪些文件已有语义提取缓存。

读取 graphify-out/.graphify_detect.json，筛选 document/paper/image 三类文件，
调用 graphify.cache.check_semantic_cache 检查缓存命中情况。

用法：
    python scripts/check_semantic_cache.py <input_path>

输入：
    graphify-out/.graphify_detect.json  — Step 2 产出

输出：
    graphify-out/.graphify_cached.json   — 命中缓存的结果（若有；无命中则删除旧文件）
    graphify-out/.graphify_uncached.txt  — 未命中缓存的 absolute 文件路径（每行一个）
    stdout                              — 缓存命中统计
"""
import json
import sys
from pathlib import Path


def main() -> None:
    if "-h" in sys.argv or "--help" in sys.argv or len(sys.argv) < 2:
        print("Usage: check_semantic_cache.py <input_path>", file=sys.stderr)
        raise SystemExit(0 if ("-h" in sys.argv or "--help" in sys.argv) else 1)

    input_path = sys.argv[1]

    from graphify.cache import check_semantic_cache

    detect_path = Path("graphify-out/.graphify_detect.json")
    detect = json.loads(detect_path.read_text(encoding="utf-8"))

    # 仅 content 文件进入语义提取；code 由 Part A（AST）覆盖，video 经 Step 2.5 转录后归入 document
    all_files = [
        f
        for cat in ("document", "paper", "image")
        for f in detect["files"].get(cat, [])
    ]

    cached_nodes, cached_edges, cached_hyperedges, uncached = check_semantic_cache(
        all_files, root=input_path
    )

    # 始终（重）写缓存文件：有命中则写，无命中则删除旧文件（#1392）
    cached_path = Path("graphify-out/.graphify_cached.json")
    if cached_nodes or cached_edges or cached_hyperedges:
        cached_path.write_text(
            json.dumps(
                {
                    "nodes": cached_nodes,
                    "edges": cached_edges,
                    "hyperedges": cached_hyperedges,
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
    else:
        cached_path.unlink(missing_ok=True)

    Path("graphify-out/.graphify_uncached.txt").write_text(
        "\n".join(uncached), encoding="utf-8"
    )

    print(
        f"Cache: {len(all_files) - len(uncached)} files hit, "
        f"{len(uncached)} files need extraction"
    )


if __name__ == "__main__":
    main()
