#!/usr/bin/env python3
"""保存 manifest、更新 cost.json 累加器、清理所有临时文件。

这是 graphify 全流程的最后一步。完成 manifest 持久化（供 --update 使用）、
累加 token 消耗到 cost.json，并清理所有 `.graphify_*` 临时文件。

用法：
    python scripts/finalize_run.py <input_path>

输入：
    graphify-out/.graphify_detect.json  — 文件检测结果
    graphify-out/.graphify_extract.json — 合并后的提取结果
    graphify-out/cost.json              — 累积 cost（若不存在则创建）

输出：
    graphify-out/.graphify_manifest.json（由 graphify.detect.save_manifest 写入）
    graphify-out/cost.json              — 更新后的累积 token 消耗
    stdout                              — 本次运行和累计 token 统计
    副作用                              — 删除 graphify-out/.graphify_* 和 chunk 临时文件
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path


def main() -> None:
    if "-h" in sys.argv or "--help" in sys.argv or len(sys.argv) < 2:
        print("Usage: finalize_run.py <input_path>", file=sys.stderr)
        raise SystemExit(0 if ("-h" in sys.argv or "--help" in sys.argv) else 1)

    input_path = sys.argv[1]

    from graphify.detect import save_manifest

    detect_path = Path("graphify-out/.graphify_detect.json")
    extract_path = Path("graphify-out/.graphify_extract.json")

    detect = json.loads(detect_path.read_text(encoding="utf-8"))
    extract = json.loads(extract_path.read_text(encoding="utf-8"))

    # 保存 manifest 供 --update 使用
    # --update 模式下 'all_files' 携带全量语料，'files' 为变更子集；
    # 全量重建时仅填充 'files'，回退处理。
    # root= relativize manifest key 到扫描根目录（与 build 同基准），
    # 使 manifest 可移植，后续 --update 能匹配缓存文件（#1417）
    save_manifest(detect.get("all_files") or detect["files"], root=input_path)

    # 更新累积 cost 跟踪器
    input_tok = extract.get("input_tokens", 0)
    output_tok = extract.get("output_tokens", 0)

    cost_path = Path("graphify-out/cost.json")
    if cost_path.exists():
        cost = json.loads(cost_path.read_text(encoding="utf-8"))
    else:
        cost = {"runs": [], "total_input_tokens": 0, "total_output_tokens": 0}

    cost["runs"].append(
        {
            "date": datetime.now(timezone.utc).isoformat(),
            "input_tokens": input_tok,
            "output_tokens": output_tok,
            "files": detect.get("total_files", 0),
        }
    )
    cost["total_input_tokens"] += input_tok
    cost["total_output_tokens"] += output_tok
    cost_path.write_text(json.dumps(cost, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"This run: {input_tok:,} input tokens, {output_tok:,} output tokens")
    print(
        f"All time: {cost['total_input_tokens']:,} input, "
        f"{cost['total_output_tokens']:,} output ({len(cost['runs'])} runs)"
    )

    # 清理所有临时文件
    temp_files = [
        "graphify-out/.graphify_detect.json",
        "graphify-out/.graphify_extract.json",
        "graphify-out/.graphify_ast.json",
        "graphify-out/.graphify_semantic.json",
        "graphify-out/.graphify_analysis.json",
    ]
    for tf in temp_files:
        Path(tf).unlink(missing_ok=True)

    # 清理 chunk 文件
    import glob as _glob
    for cf in _glob.glob("graphify-out/.graphify_chunk_*.json"):
        Path(cf).unlink(missing_ok=True)

    needs_update = Path("graphify-out/.needs_update")
    needs_update.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
