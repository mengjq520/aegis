#!/usr/bin/env python3
"""合并所有 subagent 产出的 chunk 文件为一个语义提取结果。

glob graphify-out/.graphify_chunk_*.json，汇总 nodes/edges/hyperedges 及 token 计数，
写入 graphify-out/.graphify_semantic_new.json。

用法：
    python scripts/merge_semantic_chunks.py

输入：
    graphify-out/.graphify_chunk_*.json  — subagent 产出的各 chunk

输出：
    graphify-out/.graphify_semantic_new.json  — 合并后的语义提取结果
    stdout                                    — 合并统计（chunk 数、token 数）
"""
import glob
import json
import sys
from pathlib import Path


def main() -> None:
    if "-h" in sys.argv or "--help" in sys.argv:
        print("Usage: merge_semantic_chunks.py", file=sys.stderr)
        print("Globs graphify-out/.graphify_chunk_*.json and merges them into .graphify_semantic_new.json.", file=sys.stderr)
        return

    chunks = sorted(glob.glob("graphify-out/.graphify_chunk_*.json"))
    all_nodes, all_edges, all_hyperedges = [], [], []
    total_in, total_out = 0, 0

    for c in chunks:
        d = json.loads(Path(c).read_text(encoding="utf-8"))
        all_nodes += d.get("nodes", [])
        all_edges += d.get("edges", [])
        all_hyperedges += d.get("hyperedges", [])
        total_in += d.get("input_tokens", 0)
        total_out += d.get("output_tokens", 0)

    out_path = Path("graphify-out/.graphify_semantic_new.json")
    out_path.write_text(
        json.dumps(
            {
                "nodes": all_nodes,
                "edges": all_edges,
                "hyperedges": all_hyperedges,
                "input_tokens": total_in,
                "output_tokens": total_out,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    print(
        f"Merged {len(chunks)} chunks: {total_in:,} in / {total_out:,} out tokens"
    )


if __name__ == "__main__":
    main()
