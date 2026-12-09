#!/usr/bin/env python3
"""检测指定路径下的所有支持文件，将结果写入 graphify-out/.graphify_detect.json 并打印摘要。

用法：
    python scripts/detect_files.py <input_path>

输出：
    graphify-out/.graphify_detect.json  — detect 结果（JSON）
    stdout                              — 打印摘要（total_files, total_words 及各分类文件数）
"""
import json
import sys
from pathlib import Path


def main() -> None:
    if "-h" in sys.argv or "--help" in sys.argv or len(sys.argv) < 2:
        print("Usage: detect_files.py <input_path>", file=sys.stderr)
        raise SystemExit(0 if ("-h" in sys.argv or "--help" in sys.argv) else 1)

    input_path = sys.argv[1]

    from graphify.detect import detect

    result = detect(Path(input_path))
    out_path = Path("graphify-out/.graphify_detect.json")
    out_path.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")

    # 打印摘要（与原有 SKILL.md 格式一致）
    total_files = result.get("total_files", 0)
    total_words = result.get("total_words", 0)
    files_by_type = result.get("files", {})

    print(f"Corpus: {total_files} files · ~{total_words:,} words")
    for cat, label in [
        ("code", "code"),
        ("document", "docs"),
        ("paper", "papers"),
        ("image", "images"),
        ("video", "video"),
    ]:
        count = len(files_by_type.get(cat, []))
        if count > 0:
            ext_hint = ""
            if cat == "code":
                ext_hint = " (.py .ts .go ...)"
            elif cat == "document":
                ext_hint = " (.md .txt ...)"
            elif cat == "paper":
                ext_hint = " (.pdf ...)"
            elif cat == "video":
                ext_hint = " (.mp4 .mp3 ...)"
            print(f"  {label}:     {count} files{ext_hint}")


if __name__ == "__main__":
    main()
