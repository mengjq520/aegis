#!/usr/bin/env python3
"""对检测到的代码文件执行 AST 结构化提取。

读取 graphify-out/.graphify_detect.json 中的 code 文件列表，
调用 graphify.extract 进行 AST 提取，结果写入 graphify-out/.graphify_ast.json。

用法：
    python scripts/extract_ast.py <input_path>

输入：
    graphify-out/.graphify_detect.json  — Step 2 产出

输出：
    graphify-out/.graphify_ast.json      — AST 提取结果（nodes/edges/input_tokens/output_tokens）
    stdout                              — 节点/边计数摘要
"""
import json
import sys
from pathlib import Path


def main() -> None:
    if "-h" in sys.argv or "--help" in sys.argv or len(sys.argv) < 2:
        print("Usage: extract_ast.py <input_path>", file=sys.stderr)
        raise SystemExit(0 if ("-h" in sys.argv or "--help" in sys.argv) else 1)

    input_path = sys.argv[1]

    from graphify.extract import collect_files, extract

    detect_path = Path("graphify-out/.graphify_detect.json")
    detect = json.loads(detect_path.read_text(encoding="utf-8"))

    code_files = []
    for f in detect.get("files", {}).get("code", []):
        fp = Path(f)
        if fp.is_dir():
            code_files.extend(collect_files(fp))
        else:
            code_files.append(fp)

    out_path = Path("graphify-out/.graphify_ast.json")

    if code_files:
        result = extract(code_files, cache_root=Path(input_path))
        out_path.write_text(
            json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        print(f"AST: {len(result['nodes'])} nodes, {len(result['edges'])} edges")
    else:
        empty = {"nodes": [], "edges": [], "input_tokens": 0, "output_tokens": 0}
        out_path.write_text(json.dumps(empty, ensure_ascii=False), encoding="utf-8")
        print("No code files - skipping AST extraction")


if __name__ == "__main__":
    main()
