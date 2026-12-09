#!/usr/bin/env python3
"""合并缓存命中的结果与新提取的结果，去重后写入最终语义文件。

读取 graphify-out/.graphify_cached.json 和 .graphify_semantic_new.json，
按节点 ID 去重合并，写入 graphify-out/.graphify_semantic.json。
同时清理临时文件。

用法：
    python scripts/merge_semantic_cache_and_new.py

输入：
    graphify-out/.graphify_cached.json       — 缓存命中结果
    graphify-out/.graphify_semantic_new.json — 新提取结果

输出：
    graphify-out/.graphify_semantic.json     — 去重合并后的最终语义文件
    stdout                                   — 节点/边计数摘要
"""
import json
import sys
from pathlib import Path


def main() -> None:
    if "-h" in sys.argv or "--help" in sys.argv:
        print("Usage: merge_semantic_cache_and_new.py", file=sys.stderr)
        print("Merges .graphify_cached.json and .graphify_semantic_new.json into .graphify_semantic.json.", file=sys.stderr)
        return

    cached_path = Path("graphify-out/.graphify_cached.json")
    new_path = Path("graphify-out/.graphify_semantic_new.json")

    cached = (
        json.loads(cached_path.read_text(encoding="utf-8"))
        if cached_path.exists()
        else {"nodes": [], "edges": [], "hyperedges": []}
    )
    new = (
        json.loads(new_path.read_text(encoding="utf-8"))
        if new_path.exists()
        else {"nodes": [], "edges": [], "hyperedges": []}
    )

    all_nodes = cached["nodes"] + new.get("nodes", [])
    all_edges = cached["edges"] + new.get("edges", [])
    all_hyperedges = cached.get("hyperedges", []) + new.get("hyperedges", [])

    seen: set = set()
    deduped = []
    for n in all_nodes:
        if n["id"] not in seen:
            seen.add(n["id"])
            deduped.append(n)

    merged = {
        "nodes": deduped,
        "edges": all_edges,
        "hyperedges": all_hyperedges,
        "input_tokens": new.get("input_tokens", 0),
        "output_tokens": new.get("output_tokens", 0),
    }

    out_path = Path("graphify-out/.graphify_semantic.json")
    out_path.write_text(
        json.dumps(merged, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    print(
        f"Extraction complete - {len(deduped)} nodes, {len(all_edges)} edges "
        f"({len(cached['nodes'])} from cache, {len(new.get('nodes', []))} new)"
    )

    # 清理临时文件（原 SKILL.md Step B3 末尾的 rm -f）
    for tmp in [
        "graphify-out/.graphify_cached.json",
        "graphify-out/.graphify_uncached.txt",
        "graphify-out/.graphify_semantic_new.json",
    ]:
        Path(tmp).unlink(missing_ok=True)


if __name__ == "__main__":
    main()
