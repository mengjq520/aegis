#!/usr/bin/env python3
"""校验 technical-design.md 与 requirements.md 的双向追溯，不证明设计内容正确。

用法: python3 check_design_trace.py <technical-design.md> <requirements.md>
退出码: 0 可追溯；1 存在未承接或悬空的编号；2 文件不可读、参数错误或需求文档无编号。

- requirements.md 中以表格行定义的 BR／FR／EX／API／AC 编号，每一个都须在设计文档中至少被引用一次
  （需求覆盖，对应设计文档通用检查规则 DES-B-01／B-04／J-04）。
- 设计文档引用的 BR／FR／EX／API／AC 编号须在 requirements.md 中存在（不引入需求外条目，DES-B-03／L-05）。
- 详细设计（103）的每个模块 2.k.4 逻辑控制须引用至少一个需求编号。
- 编号按“前缀 + 数值”比较，BR-1 与 BR-001 视为同一编号。
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_design import Doc  # noqa: E402

DEF_ROW = re.compile(r"^\|\s*((?:BR|FR|EX|API|AC)-\d+)\s*\|")
REF = re.compile(r"(?<![A-Za-z0-9])((?:BR|FR|EX|API|AC)-\d+)(?!\d)")
MODULE = re.compile(r"^2\.(\d+) .+（模块编号：.+）$")


def key(rid):
    prefix, num = rid.rsplit("-", 1)
    return prefix, int(num)


def requirement_ids(text):
    ids = {}
    fence = False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            fence = not fence
            continue
        m = None if fence else DEF_ROW.match(line.strip())
        if m:
            ids.setdefault(key(m.group(1)), m.group(1))
    return ids


def check(design, requirements):
    req = requirement_ids(requirements)
    if not req:
        return None
    refs = {}
    for n, line in enumerate(design.splitlines(), 1):
        for m in REF.finditer(line):
            refs.setdefault(key(m.group(1)), (m.group(1), n))
    errors = []
    order = ("FR", "BR", "EX", "API", "AC")
    for k in sorted(set(req) - set(refs), key=lambda x: (order.index(x[0]), x[1])):
        errors.append(f"需求 {req[k]} 未被设计承接：在对应模块的逻辑控制、测试要点或追溯说明中引用它")
    for k in sorted(set(refs) - set(req), key=lambda x: (order.index(x[0]), x[1])):
        rid, n = refs[k]
        errors.append(f"第 {n} 行：引用的 {rid} 在 requirements.md 中不存在（设计不得引入需求外条目；确需新增先回需求侧）")

    doc = Doc(design)
    if doc.heads and doc.heads[0][1] == "详细设计说明书":
        for i, (lv, t, _) in enumerate(doc.heads):
            m = MODULE.match(t) if lv == 2 else None
            if not m:
                continue
            k = m.group(1)
            logic = next((j for j in doc.children(i) if doc.heads[j][1].startswith(f"2.{k}.4 ")), None)
            if logic is not None and not any(REF.search(s) for _, s in doc.body(logic)):
                errors.append(f"「{t}」：2.{k}.4 逻辑控制未引用任何 FR／BR／EX／API／AC 编号")
    return errors


def main(argv):
    if len(argv) != 3:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    try:
        design = Path(argv[1]).read_text(encoding="utf-8")
        requirements = Path(argv[2]).read_text(encoding="utf-8")
    except OSError as exc:
        print(f"ERROR  无法读取文件：{exc}", file=sys.stderr)
        return 2
    errors = check(design, requirements)
    if errors is None:
        print("ERROR  requirements.md 中未找到 BR／FR／EX／API／AC 编号行", file=sys.stderr)
        return 2
    if errors:
        for e in errors:
            print(f"FAIL  {e}")
        return 1
    print("OK  需求编号均被设计承接，设计引用的编号均存在于需求文档")
    print("NOTE  本校验不证明承接内容与需求语义一致")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
