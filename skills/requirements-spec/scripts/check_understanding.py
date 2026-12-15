#!/usr/bin/env python3
"""校验需求理解稿的可裁决性，不证明业务真实性。

用法: python3 check_understanding.py <understanding.md>
退出码:
  0 通过：每条业务期望有来源或挂到疑点，每个疑点有候选、区分输入、反证、证据与结论
  1 未通过（按输出逐条补调查后重跑）
  2 文件不可读

理解稿只要求三个二级标题：`## 目标`、`## 业务期望`、`## 疑点`，其余内容格式自由。
- 业务期望：每个列表项带 `[源:<定位>]`；没有来源的写 `[推断]` 并注明 `见 Q-n`，把它变成疑点。
- 疑点：每个疑点以 `### Q-n <问题>` 开头，下列字段各占一行：
  `- 候选：`（至少两行）、`- 区分输入：`、`- 反证（子代理）：` 或 `- 反证（自检）：`、
  `- 证据：`、`- 结论：已确认｜默认采用｜阻塞 …`。
  没有疑点时，`## 疑点` 下写一行 `无疑点：<依据>`。
设计说明、旧设计，以及引用 Q-/BR-/FR-/EX-/API-/AC-/CHG- 编号的早先产出只作线索：来源、证据或结论依据只引用它们时不通过。
任何字段写“待补”“TBD”“TODO”等占位内容不通过。
结论为默认采用时须带 [源:<定位>]，或写明各候选解释结果相同。
业务期望按列表顺序编号为 期望-1、期望-2……，供 requirements.md 引用。
"""
import re
import sys
from pathlib import Path

REQUIRED = ("目标", "业务期望", "疑点")
ITEM = re.compile(r"^\s*(?:[-*]|\d+[.、])\s+(.*)$")
SOURCE = re.compile(r"\[源[:：]\s*[^\]\s][^\]]*\]")
INFERRED_REF = re.compile(r"\[推断\].*?见\s*(Q-\d+)")
DOUBT = re.compile(r"^###\s+(Q-\d+)\s+\S")
FIELD = re.compile(r"^\s*-\s*(候选|区分输入|反证（(?:子代理|自检)）|证据|结论)\s*[:：]\s*(.*)$")
RULING = re.compile(r"^(已确认|默认采用|阻塞)")
DESIGN_REF = re.compile(r"design_description|pre_task_design|technical-design|设计说明书|旧设计|设计任务描述")
DERIVED_REF = re.compile(r"(?<![A-Za-z])(?:Q|BR|FR|EX|API|AC|CHG)-\d+")
CODE_LOCATOR = re.compile(r"/|\.\w{1,5}\b|:\d+|@\w|svn|git show", re.I)
DEFAULT_BASIS = re.compile(r"结果(?:相同|一致|不变)|不改变[^，。；]*结果|不影响[^，。；]*(?:金额|结果|范围|验收)")
PLACEHOLDER = re.compile(r"(?<!等)待(?:补|填|更新)|稍后补|(?<![A-Za-z])(?:TBD|TODO|FIXME)(?![A-Za-z])|【填写", re.I)
LOCATOR = re.compile(r"(/|\.\w{1,5}\b|@|:\d+|#L?\d+|回读|回执|get_\w+|svn|git show)")


def clue_only(text):
    """True when every part cites only a design conclusion or an earlier aegis output.

    Q-/BR-/FR-/EX-/API-/AC-/CHG- numbers come from earlier requirement or design
    documents, so text quoting them is derived, not an original source.
    """
    parts = [p for p in re.split(r"[；;\]]", text) if p.strip(" []源:：")]

    def clue(part):
        return DESIGN_REF.search(part) or (DERIVED_REF.search(part) and not CODE_LOCATOR.search(part))

    return bool(parts) and all(clue(p) for p in parts)


def sections(text):
    found, name = {}, None
    for line in text.splitlines():
        m = re.match(r"^##\s+(\S.*?)\s*$", line)
        if m and not line.startswith("###"):
            name = m.group(1)
            found[name] = []
        elif name:
            found[name].append(line)
    return found


def check_expectations(lines, doubt_ids):
    errors, items = [], 0
    for line in lines:
        m = ITEM.match(line)
        if not m:
            continue
        items += 1
        body = m.group(1)
        if PLACEHOLDER.search(body):
            errors.append(f"业务期望仍是占位内容：{body[:40]}")
            continue
        if SOURCE.search(body):
            if clue_only(" ".join(SOURCE.findall(body))):
                errors.append(f"业务期望只以设计结论或派生内容为来源：{body[:40]}（设计说明与引用 Q-/BR-/CHG- 等编号的早先产出只作线索，引用需求原件、评审或目标版本证据）")
            continue
        ref = INFERRED_REF.search(body)
        if not ref:
            errors.append(f"业务期望缺来源：{body[:40]}（加 [源:<定位>]，或写 [推断] 并注明 见 Q-n）")
        elif ref.group(1) not in doubt_ids:
            errors.append(f"业务期望引用了不存在的疑点 {ref.group(1)}：{body[:40]}")
    if not items:
        errors.append("## 业务期望 下没有列表项")
    return errors


def parse_doubts(lines):
    doubts, current = {}, None
    for line in lines:
        m = DOUBT.match(line)
        if m:
            current = doubts.setdefault(m.group(1), {"候选": []})
            continue
        f = FIELD.match(line)
        if current is not None and f and f.group(2).strip():
            key = "反证" if f.group(1).startswith("反证") else f.group(1)
            if key == "候选":
                current["候选"].append(f.group(2).strip())
            else:
                current[key] = f.group(2).strip()
    return doubts


def check_doubts(lines, doubts):
    if not doubts:
        if any(re.match(r"^\s*无疑点[:：]\s*\S", l) for l in lines):
            return []
        return ["## 疑点 下既无 ### Q-n 疑点，也无“无疑点：<依据>”"]
    errors = []
    for qid, d in doubts.items():
        if len(d["候选"]) < 2:
            errors.append(f"{qid} 候选解释少于两条")
        for key in ("区分输入", "反证", "证据", "结论"):
            if key not in d:
                errors.append(f"{qid} 缺少 {key}" + ("（写明 反证（子代理） 或 反证（自检））" if key == "反证" else ""))
        for key, value in [("候选", c) for c in d["候选"]] + [(k, v) for k, v in d.items() if k != "候选"]:
            if PLACEHOLDER.search(value):
                errors.append(f"{qid} {key} 仍是占位内容（{PLACEHOLDER.search(value).group(0)}）；反证未返回前不能成文")
        if "证据" in d and clue_only(d["证据"]):
            errors.append(f"{qid} 证据只引用设计结论或派生内容（补需求原件、评审或目标版本证据）")
        elif "证据" in d and not LOCATOR.search(d["证据"]):
            errors.append(f"{qid} 证据没有可回读的定位（路径、行号、提交、回执或接口回读）")
        if "结论" in d and not RULING.match(d["结论"]):
            errors.append(f"{qid} 结论须以 已确认、默认采用 或 阻塞 开头")
        elif SOURCE.search(d.get("结论", "")) and clue_only(" ".join(SOURCE.findall(d["结论"]))) and not DEFAULT_BASIS.search(d["结论"]):
            errors.append(f"{qid} 结论依据只引用设计结论或派生内容（Q-/BR-/CHG- 等编号来自早先产出，不是原始依据）；找不到原始依据且会改变结果时写 阻塞")
        elif d.get("结论", "").startswith("默认采用") and not (SOURCE.search(d["结论"]) or DEFAULT_BASIS.search(d["结论"])):
            errors.append(f"{qid} 默认采用缺依据：结论带 [源:<定位>]，或写明各候选解释结果相同；会改变结果又无依据时结论写 阻塞")
    return errors


def check(text):
    found = sections(text)
    errors = [f"缺少二级标题 ## {name}" for name in REQUIRED if name not in found]
    if errors:
        return errors, {}
    if not any(l.strip() for l in found["目标"]):
        errors.append("## 目标 为空")
    doubts = parse_doubts(found["疑点"])
    errors += check_expectations(found["业务期望"], set(doubts))
    errors += check_doubts(found["疑点"], doubts)
    return errors, doubts


def main(argv):
    if len(argv) != 2:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    try:
        text = Path(argv[1]).read_text(encoding="utf-8")
    except OSError as exc:
        print(f"ERROR  无法读取理解稿：{exc}", file=sys.stderr)
        return 2
    errors, doubts = check(text)
    if errors:
        for e in errors:
            print(f"FAIL  {e}")
        return 1
    blocking = sum(d.get("结论", "").startswith("阻塞") for d in doubts.values())
    print(f"OK  理解稿可裁决性校验通过：疑点 {len(doubts)} 个，阻塞 {blocking} 个")
    print("NOTE  本校验不证明业务事实或证据真实性")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
