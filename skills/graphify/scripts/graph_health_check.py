#!/usr/bin/env python3
"""图健康检查（只读诊断，永不 abort）。

对提取结果执行非破坏性诊断，检测边坍缩、悬空/缺失端点、自环等问题。
这是增量更新和 AST/LLM ID 不匹配时的静默损坏模式。
只读；无论结果如何都返回 0。

用法：
    python scripts/graph_health_check.py <input_path> [--directed]

输入：
    graphify-out/.graphify_extract.json  — 合并后的提取结果

输出：
    stdout  — 诊断报告（人类可读）
    退出码  — 始终为 0
"""
import json
import sys
from pathlib import Path


def main() -> None:
    if "-h" in sys.argv or "--help" in sys.argv or len(sys.argv) < 2:
        print("Usage: graph_health_check.py <input_path> [--directed]", file=sys.stderr)
        raise SystemExit(0 if ("-h" in sys.argv or "--help" in sys.argv) else 1)

    input_path = sys.argv[1]
    directed = "--directed" in sys.argv

    from graphify.diagnostics import (
        diagnose_extraction,
        format_diagnostic_report,
    )

    extraction_path = Path("graphify-out/.graphify_extract.json")
    extraction = json.loads(extraction_path.read_text(encoding="utf-8"))

    summary = diagnose_extraction(extraction, directed=directed, root=input_path)
    print(format_diagnostic_report(summary))

    flags = [
        f"{summary[k]} {label}"
        for k, label in (
            ("dangling_endpoint_edges", "dangling-endpoint edges"),
            ("missing_endpoint_edges", "missing-endpoint edges"),
            ("self_loop_edges", "self-loop edges"),
            ("directed_same_endpoint_collapsed_edges", "collapsed (directed) edges"),
            (
                "undirected_same_endpoint_collapsed_edges",
                "collapsed (undirected) edges",
            ),
        )
        if summary.get(k, 0)
    ]

    if flags:
        print(
            "GRAPH HEALTH WARNING: " + "; ".join(flags)
            + " - graph may be incomplete/corrupt."
        )
    else:
        print("Graph health: OK (no dangling/missing/collapsed edges).")


if __name__ == "__main__":
    main()
