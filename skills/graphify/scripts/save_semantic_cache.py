#!/usr/bin/env python3
"""将新提取的语义结果保存到 graphify 缓存中。

读取 graphify-out/.graphify_semantic_new.json，调用 graphify.cache.save_semantic_cache
写入持久缓存。

用法：
    python scripts/save_semantic_cache.py <input_path>

输入：
    graphify-out/.graphify_semantic_new.json  — Step B3 合并产物

输出：
    stdout  — 缓存文件数
"""
import json
import sys
from pathlib import Path


def main() -> None:
    if "-h" in sys.argv or "--help" in sys.argv or len(sys.argv) < 2:
        print("Usage: save_semantic_cache.py <input_path>", file=sys.stderr)
        raise SystemExit(0 if ("-h" in sys.argv or "--help" in sys.argv) else 1)

    input_path = sys.argv[1]

    from graphify.cache import save_semantic_cache

    new_path = Path("graphify-out/.graphify_semantic_new.json")
    new = (
        json.loads(new_path.read_text(encoding="utf-8"))
        if new_path.exists()
        else {"nodes": [], "edges": [], "hyperedges": []}
    )

    saved = save_semantic_cache(
        new.get("nodes", []),
        new.get("edges", []),
        new.get("hyperedges", []),
        root=input_path,
    )
    print(f"Cached {saved} files")


if __name__ == "__main__":
    main()
