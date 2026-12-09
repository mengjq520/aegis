#!/usr/bin/env python3
"""写入一个空的语义提取结果文件，供 Part C 合并使用。

用法：
    python scripts/init_empty_semantic.py

输出：
    graphify-out/.graphify_semantic.json  — 空结构（nodes/edges/hyperedges 均为空数组）
"""
import json
import sys
from pathlib import Path


def main() -> None:
    if "-h" in sys.argv or "--help" in sys.argv:
        print("Usage: init_empty_semantic.py", file=sys.stderr)
        print("Writes an empty graphify-out/.graphify_semantic.json.", file=sys.stderr)
        return

    empty = {
        "nodes": [],
        "edges": [],
        "hyperedges": [],
        "input_tokens": 0,
        "output_tokens": 0,
    }
    out_path = Path("graphify-out/.graphify_semantic.json")
    out_path.write_text(json.dumps(empty, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
