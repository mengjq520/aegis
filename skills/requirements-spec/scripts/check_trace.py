#!/usr/bin/env python3
"""校验 requirements.md 的每条需求都能追溯到需求理解稿，不证明业务真实性。

用法: python3 check_trace.py <requirements.md> <understanding.md>
退出码: 0 可追溯；1 存在无出处或不一致的条目；2 文件不可读或参数错误。

- 理解稿的业务期望按 `## 业务期望` 下列表项的顺序编号为 期望-1、期望-2……
- BR／FR／EX／API 行须引用至少一个 `期望-N` 或 `Q-n`，且编号在理解稿中存在。
- AC 行须引用至少一个存在的 BR／FR／EX／API，或直接引用 `期望-N`／`Q-n`。
- 第 12 章的 Q 编号与理解稿疑点一一对应，状态与理解稿结论一致：
  已确认→已确认，默认采用→默认采用，阻塞→待确认（阻塞）。
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_understanding import ITEM, parse_doubts, sections  # noqa: E402

ROW = re.compile(r"^\|\s*((BR|FR|EX|API)-\d+|AC-\d+|Q-\d+)\s*\|")
EXPECT_REF = re.compile(r"期望-(\d+)")
Q_REF = re.compile(r"\bQ-\d+\b")
REQ_REF = re.compile(r"\b(?:BR|FR|EX|API)-\d+\b")
STATUS = {"已确认": "已确认", "默认采用": "默认采用", "阻塞": "待确认（阻塞）"}


def understanding_ids(text):
    found = sections(text)
    expectations = sum(1 for l in found.get("业务期望", []) if ITEM.match(l))
    doubts = parse_doubts(found.get("疑点", []))
    return expectations, doubts


def requirement_rows(text):
    rows = {}
    for line in text.splitlines():
        m = ROW.match(line.strip())
        if m:
            rows.setdefault(m.group(1), line.strip())
    return rows


def check(requirements, understanding):
    expectations, doubts = understanding_ids(understanding)
    rows = requirement_rows(requirements)
    errors = []

    def bad_refs(line):
        missing = [f"期望-{n}" for n in EXPECT_REF.findall(line) if not 1 <= int(n) <= expectations]
        missing += [q for q in Q_REF.findall(line) if q not in doubts]
        return missing

    for rid, line in rows.items():
        if rid.startswith("Q-"):
            continue
        body = line.split("|", 2)[2]
        missing = bad_refs(body)
        if missing:
            errors.append(f"{rid} 引用了理解稿中不存在的编号：{'、'.join(missing)}")
        has_source = EXPECT_REF.search(body) or Q_REF.search(body)
        if rid.startswith("AC-"):
            linked = [r for r in REQ_REF.findall(body) if r in rows]
            if not has_source and not linked:
                errors.append(f"{rid} 没有对应的 BR／FR／EX／API，也没有引用 期望-N 或 Q-n")
        elif not has_source:
            errors.append(f"{rid} 没有出处：写明理解稿中的 期望-N 或 Q-n；理解稿没有的规则先回到调查列为疑点")

    listed = {rid for rid in rows if rid.startswith("Q-")}
    for qid in sorted(set(doubts) - listed):
        errors.append(f"理解稿疑点 {qid} 未写入第 12 章")
    for qid in sorted(listed - set(doubts)):
        errors.append(f"第 12 章 {qid} 在理解稿中不存在")
    for qid in sorted(listed & set(doubts)):
        ruling = doubts[qid].get("结论", "")
        expected = next((v for k, v in STATUS.items() if ruling.startswith(k)), None)
        cells = [c.strip() for c in rows[qid].strip("|").split("|")]
        if expected and expected not in cells:
            errors.append(f"第 12 章 {qid} 状态应为“{expected}”，与理解稿结论一致")
    return errors


def main(argv):
    if len(argv) != 3:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    try:
        requirements = Path(argv[1]).read_text(encoding="utf-8")
        understanding = Path(argv[2]).read_text(encoding="utf-8")
    except OSError as exc:
        print(f"ERROR  无法读取文件：{exc}", file=sys.stderr)
        return 2
    errors = check(requirements, understanding)
    if errors:
        for e in errors:
            print(f"FAIL  {e}")
        return 1
    print("OK  需求条目均可追溯到需求理解稿")
    print("NOTE  本校验不证明引用内容与条目语义一致")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
