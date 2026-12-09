#!/usr/bin/env python3
"""构建知识图谱：聚类、分析、生成报告并导出。

读取 graphify-out/.graphify_extract.json 和 .graphify_detect.json，
依次执行 build → cluster → score → analyze → report → export。
包含两大安全守卫：
  1. 空图守卫：若构建后节点数为 0，exit 1（不覆盖已有制品）
  2. 防缩容守卫：若新图节点数少于已有 graph.json，拒绝写入（#479）

用法：
    python scripts/build_graph.py <input_path> [--directed]

输入：
    graphify-out/.graphify_extract.json  — 合并后的提取结果
    graphify-out/.graphify_detect.json   — 文件检测结果

输出：
    graphify-out/graph.json                — 图数据（NetworkX JSON）
    graphify-out/GRAPH_REPORT.md           — 审计报告
    graphify-out/.graphify_analysis.json   — 分析数据（communities/cohesion/gods/surprises/questions）
    stdout                                 — 节点/边/社区计数
"""
import json
import sys
from pathlib import Path


def main() -> None:
    if "-h" in sys.argv or "--help" in sys.argv or len(sys.argv) < 2:
        print("Usage: build_graph.py <input_path> [--directed]", file=sys.stderr)
        raise SystemExit(0 if ("-h" in sys.argv or "--help" in sys.argv) else 1)

    input_path = sys.argv[1]
    directed = "--directed" in sys.argv

    from graphify.build import build_from_json
    from graphify.cluster import cluster, score_all
    from graphify.analyze import god_nodes, surprising_connections, suggest_questions
    from graphify.report import generate
    from graphify.export import to_json

    extraction_path = Path("graphify-out/.graphify_extract.json")
    detection_path = Path("graphify-out/.graphify_detect.json")

    extraction = json.loads(extraction_path.read_text(encoding="utf-8"))
    detection = json.loads(detection_path.read_text(encoding="utf-8"))

    # root= 与 --update runbook 对齐（#1361）：relativize source_file 到统一基准
    G = build_from_json(extraction, root=input_path, directed=directed)

    # 空图守卫：空提取不得覆盖已有 graph.json / GRAPH_REPORT.md / analysis（#1392）
    if G.number_of_nodes() == 0:
        print("ERROR: Graph is empty - extraction produced no nodes.")
        print(
            "Possible causes: all files were skipped, binary-only corpus, "
            "or extraction failed."
        )
        raise SystemExit(1)

    communities = cluster(G)
    cohesion = score_all(G, communities)
    tokens = {
        "input": extraction.get("input_tokens", 0),
        "output": extraction.get("output_tokens", 0),
    }
    gods = god_nodes(G)
    surprises = surprising_connections(G, communities)
    labels = {cid: "Community " + str(cid) for cid in communities}
    # 占位问题 — 在 Step 5 用真实标签重新生成
    questions = suggest_questions(G, communities, labels)

    # 先导出，尊重 #479 防缩容守卫：若新图更小则 to_json 返回 False，不写文件
    wrote = to_json(G, communities, "graphify-out/graph.json")
    if not wrote:
        print(
            "ERROR: refused to shrink graphify-out/graph.json "
            "(existing graph has more nodes; #479)."
        )
        print(
            "If this shrink is intentional (you deleted files), "
            "re-run a full build with --force."
        )
        raise SystemExit(1)

    report = generate(
        G,
        communities,
        cohesion,
        labels,
        gods,
        surprises,
        detection,
        tokens,
        input_path,
        suggested_questions=questions,
    )
    Path("graphify-out/GRAPH_REPORT.md").write_text(report, encoding="utf-8")

    analysis = {
        "communities": {str(k): v for k, v in communities.items()},
        "cohesion": {str(k): v for k, v in cohesion.items()},
        "gods": gods,
        "surprises": surprises,
        "questions": questions,
    }
    Path("graphify-out/.graphify_analysis.json").write_text(
        json.dumps(analysis, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    print(
        f"Graph: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges, "
        f"{len(communities)} communities"
    )


if __name__ == "__main__":
    main()
