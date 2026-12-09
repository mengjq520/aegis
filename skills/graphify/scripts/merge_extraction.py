#!/usr/bin/env python3
"""合并 AST 结构提取与语义提取结果，写入最终提取文件。

读取 graphify-out/.graphify_ast.json 和 .graphify_semantic.json，
按节点 ID 去重合并（AST 节点优先），写入 graphify-out/.graphify_extract.json。

用法：
    python scripts/merge_extraction.py

输入：
    graphify-out/.graphify_ast.json      — Part A AST 提取
    graphify-out/.graphify_semantic.json — Part B 语义提取

输出：
    graphify-out/.graphify_extract.json  — 合并后的提取结果
    stdout                              — 节点/边计数摘要
"""
import json
import sys
from pathlib import Path


def main() -> None:
    if "-h" in sys.argv or "--help" in sys.argv:
        print("Usage: merge_extraction.py", file=sys.stderr)
        print("Merges .graphify_ast.json and .graphify_semantic.json into .graphify_extract.json.", file=sys.stderr)
        return

    ast_path = Path("graphify-out/.graphify_ast.json")
    sem_path = Path("graphify-out/.graphify_semantic.json")

    ast = json.loads(ast_path.read_text(encoding="utf-8"))
    sem = json.loads(sem_path.read_text(encoding="utf-8"))

    # AST 节点优先，语义节点按 ID 去重追加
    seen = {n["id"] for n in ast["nodes"]}
    merged_nodes = list(ast["nodes"])
    for n in sem["nodes"]:
        if n["id"] not in seen:
            merged_nodes.append(n)
            seen.add(n["id"])

    merged_edges = ast["edges"] + sem["edges"]
    merged_hyperedges = sem.get("hyperedges", [])

    merged = {
        "nodes": merged_nodes,
        "edges": merged_edges,
        "hyperedges": merged_hyperedges,
        "input_tokens": sem.get("input_tokens", 0),
        "output_tokens": sem.get("output_tokens", 0),
    }

    out_path = Path("graphify-out/.graphify_extract.json")
    out_path.write_text(
        json.dumps(merged, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    total_nodes = len(merged_nodes)
    total_edges = len(merged_edges)
    print(
        f"Merged: {total_nodes} nodes, {total_edges} edges "
        f"({len(ast['nodes'])} AST + {len(sem['nodes'])} semantic)"
    )


if __name__ == "__main__":
    main()
