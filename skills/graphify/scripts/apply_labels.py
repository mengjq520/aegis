#!/usr/bin/env python3
"""用真实社区标签重新生成报告并保存标签文件。

读取已有分析数据和新的 labels dict，重建图、重新生成问题和报告。

用法：
    python scripts/apply_labels.py <input_path> <labels_json> [--directed]

    labels_json 可以是：
      - JSON 文件路径（如 graphify-out/.graphify_labels.json）
      - 内联 JSON 字符串（如 '{"0":"Auth","1":"Data"}'）

参数：
    input_path   扫描根目录
    labels_json  JSON 文件路径或内联 JSON 字符串，格式如 {"0": "Name", ...}
    --directed   可选，构建有向图

输入：
    graphify-out/.graphify_extract.json   — 合并后的提取结果
    graphify-out/.graphify_detect.json    — 文件检测结果
    graphify-out/.graphify_analysis.json  — Step 4 产出的分析数据

输出：
    graphify-out/GRAPH_REPORT.md          — 更新后的审计报告
    graphify-out/.graphify_labels.json    — 社区标签
    stdout                                — 确认信息
"""
import json
import sys
from pathlib import Path


def resolve_labels(raw: str) -> dict:
    """将参数解析为 labels dict。
    先尝试作为文件路径，失败则尝试作为内联 JSON 字符串。
    """
    candidate_path = Path(raw)
    if candidate_path.exists():
        return json.loads(candidate_path.read_text(encoding="utf-8"))
    return json.loads(raw)


def main() -> None:
    if "-h" in sys.argv or "--help" in sys.argv or len(sys.argv) < 3:
        print(
            "Usage: apply_labels.py <input_path> <labels_json> [--directed]",
            file=sys.stderr,
        )
        raise SystemExit(0 if ("-h" in sys.argv or "--help" in sys.argv) else 1)

    input_path = sys.argv[1]
    labels_raw = sys.argv[2]
    directed = "--directed" in sys.argv

    labels = resolve_labels(labels_raw)

    from graphify.build import build_from_json
    from graphify.cluster import score_all
    from graphify.analyze import god_nodes, surprising_connections, suggest_questions
    from graphify.report import generate

    extract_path = Path("graphify-out/.graphify_extract.json")
    detect_path = Path("graphify-out/.graphify_detect.json")
    analysis_path = Path("graphify-out/.graphify_analysis.json")

    extraction = json.loads(extract_path.read_text(encoding="utf-8"))
    detection = json.loads(detect_path.read_text(encoding="utf-8"))
    analysis = json.loads(analysis_path.read_text(encoding="utf-8"))

    # root= 与 Step 4 / --update runbook 对齐（#1361）
    G = build_from_json(extraction, root=input_path, directed=directed)
    communities = {int(k): v for k, v in analysis["communities"].items()}
    cohesion = {int(k): v for k, v in analysis["cohesion"].items()}
    tokens = {
        "input": extraction.get("input_tokens", 0),
        "output": extraction.get("output_tokens", 0),
    }

    # 用真实社区标签重新生成问题
    questions = suggest_questions(G, communities, labels)

    report = generate(
        G,
        communities,
        cohesion,
        labels,
        analysis["gods"],
        analysis["surprises"],
        detection,
        tokens,
        input_path,
        suggested_questions=questions,
    )
    Path("graphify-out/GRAPH_REPORT.md").write_text(report, encoding="utf-8")

    labels_path = Path("graphify-out/.graphify_labels.json")
    labels_path.write_text(
        json.dumps({str(k): v for k, v in labels.items()}, ensure_ascii=False),
        encoding="utf-8",
    )

    print("Report updated with community labels")


if __name__ == "__main__":
    main()
