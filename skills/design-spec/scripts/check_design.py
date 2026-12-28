#!/usr/bin/env python3
"""校验 technical-design.md 是否符合固定设计模板（以 references/ 下的模板为唯一契约）。

用法: python3 check_design.py <technical-design.md> [--type 102|103|106]
  不带 --type 时按文档标题自动识别：概要设计说明书=102、详细设计说明书=103、架构设计说明书=106。
退出码:
  0 通过
  1 格式错误（按输出逐条修正后重跑）
  2 文件不可读或设计类型无法识别
  3 格式通过，但待确认表中存在“待确认（阻塞）”，设计待确认，不得回填或建单
"""
import re
import sys
from pathlib import Path

REFS = Path(__file__).resolve().parent.parent / "references"
TEMPLATES = {
    "102": ("概要设计说明书", "design-102-outline-template.md"),
    "103": ("详细设计说明书", "design-103-detailed-template.md"),
    "106": ("架构设计说明书", "design-106-architecture-template.md"),
}
TITLE_TO_TYPE = {v[0]: k for k, v in TEMPLATES.items()}
HEADER_KEYS = ["项目名称", "项目简称", "项目编号", "文档版本", "编制人员", "编制日期"]
NA_BY_TITLE = ("（可选）", "（适用时）")
NA_EXTRA = {"106": {"8.4"}}                       # 标题未标可选、但模板明示可写“不涉及”的章节
BLOCKING = "待确认（阻塞）"
PLACEHOLDERS = [
    (r"【(填写|请|待|示例)[^】]*】", "占位符"),
    (r"\bTBD\b", "TBD"),
    (r"待补", "待补"),
    (r"^> 填写说明", "未删除的填写说明"),
    (r"YYYY-MM-DD", "未替换的日期占位"),
]
FORBIDDEN = [
    (r"^锚点 ", "锚点行已取消"),
    (r"\[已核实[^\]]*\]", "“已核实”标签不写入设计文档，直接写证据；仅保留 [推断]"),
    (r"流程运行|real_workload|download_attachment|OAuth|task-handoff|recovery_manifest|复跑", "运行记录不得写入设计文档"),
    (r"\.(?:aegis|dev-cli)[/\\]", "本地运行缓存路径（.aegis/、.dev-cli/）不得写入设计文档；请改用仓库路径、需求/任务编号或平台链接"),
]
# 模糊表述（对应设计文档通用检查规则 DES-L-03）：只收录误报低的词，“部分/相关/合理”等常见正常搭配不列入。
VAGUE = re.compile(r"适当|尽量|必要时|大量|视情况|优化算法|按规则计算|满足业务需求|相关配置|等参数")
LIMIT_LABEL = re.compile(r"^- \*\*(.+?)：\*\*(.*)$")
SECTION_REF = re.compile(r"§\s*(\d+(?:\.\d+)*)")
ERROR_REF = re.compile(r"(?<![A-Za-z0-9])E-\d+(?!\d)")
QUESTION_REF = re.compile(r"(?<![A-Za-z0-9-])Q\d{3}(?!\d)")
LEAD_NUM = re.compile(r"^(\d+(?:\.\d+)*)\s")


def split_row(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def is_sep(line):
    return re.fullmatch(r"\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?", line.strip()) is not None


class Doc:
    """把 Markdown 解析成标题树；忽略代码围栏内的内容。"""

    def __init__(self, text):
        self.lines = text.split("\n")
        self.heads = []          # (level, title, line_no, start_idx)
        self.fenced = set()      # 围栏内的行号（1 起）
        fence = False
        for i, raw in enumerate(self.lines, 1):
            if raw.strip().startswith("```"):
                fence = not fence
                self.fenced.add(i)
                continue
            if fence:
                self.fenced.add(i)
                continue
            m = re.match(r"^(#{1,3}) (.+?)\s*$", raw)
            if m:
                self.heads.append((len(m.group(1)), m.group(2), i))

    def span(self, idx, include_children=False):
        """第 idx 个标题的正文行区间 [a, b)（行号 1 起，a 为标题下一行）。"""
        level, _, ln = self.heads[idx]
        end = len(self.lines) + 1
        for lv, _, l2 in self.heads[idx + 1:]:
            if include_children and lv > level:
                continue
            end = l2
            break
        return ln + 1, end

    def body(self, idx, include_children=False):
        a, b = self.span(idx, include_children)
        return [(n, self.lines[n - 1]) for n in range(a, b)]

    def children(self, idx):
        level = self.heads[idx][0]
        out = []
        for j in range(idx + 1, len(self.heads)):
            if self.heads[j][0] <= level:
                break
            if self.heads[j][0] == level + 1:
                out.append(j)
        return out

    def tables(self, rows):
        """rows: [(行号, 文本)]；返回 [(表头单元格元组, [数据行单元格列表], 起始行号)]。围栏内跳过。"""
        out, cur = [], []
        for n, s in rows + [(0, "")]:
            if n in self.fenced:
                continue
            if s.strip().startswith("|"):
                cur.append((n, s))
                continue
            if cur:
                hdr = split_row(cur[0][1])
                data = [split_row(t) for _, t in cur[1:] if not is_sep(t)]
                out.append((tuple(hdr), data, cur[0][0]))
                cur = []
        return out


def norm_mod(title):
    """详细设计模块号归一：2.k.x → 2.k.x，便于跨模块比对。"""
    return re.sub(r"^2\.\d+", "2.k", title)


def is_na(rows):
    for _, s in rows:
        if s.strip():
            return s.strip().startswith("不涉及")
    return False


def na_reason(rows):
    for _, s in rows:
        if s.strip():
            return s.strip()[len("不涉及："):].strip() if s.strip().startswith("不涉及：") else ""
    return ""


def na_allowed(title, dtype):
    num = (LEAD_NUM.match(title) or [None, ""])[1]
    return any(t in title for t in NA_BY_TITLE) or num in NA_EXTRA.get(dtype, set())


def build_contract(tdoc, dtype):
    """从模板抽出契约：H1/H2/H3 标题序列及每个标题下的表头。"""
    c = {"h1": [], "h2": [], "h3": {}, "tables": []}
    cur_h1 = cur_h2 = None
    for i, (lv, t, _) in enumerate(tdoc.heads):
        if lv == 1:
            c["h1"].append(t)
            cur_h1, cur_h2 = t, None
        elif lv == 2:
            cur_h2 = t
            c["h2"].append(t)
            c["h3"][t] = []
        elif lv == 3 and cur_h2:
            c["h3"][cur_h2].append(t)
    # 表头（按“最近的 H3 或 H2 或 H1”归属）
    for i, (lv, t, _) in enumerate(tdoc.heads):
        for hdr, _data, _ln in tdoc.tables(tdoc.body(i)):
            c["tables"].append((i, hdr))
    return c


def main():
    args = sys.argv[1:]
    dtype_arg = None
    if "--type" in args:
        k = args.index("--type")
        dtype_arg = args[k + 1] if k + 1 < len(args) else None
        del args[k:k + 2]
    if len(args) != 1:
        print(__doc__)
        return 2
    try:
        text = Path(args[0]).read_text(encoding="utf-8")
    except Exception as e:
        print(f"无法读取文件: {e}")
        return 2
    doc = Doc(text)
    if not doc.heads or doc.heads[0][0] != 1:
        print("文件首个标题必须是 H1（设计说明书名称）")
        return 2
    dtype = TITLE_TO_TYPE.get(doc.heads[0][1])
    if dtype_arg and dtype and dtype_arg != dtype:
        print(f"类型不符：--type {dtype_arg}，文档标题「{doc.heads[0][1]}」对应 {dtype}")
        return 1
    dtype = dtype_arg or dtype
    if dtype not in TEMPLATES:
        print("无法识别设计类型：文档标题必须是 概要设计说明书 / 详细设计说明书 / 架构设计说明书，或用 --type 指定 102/103/106")
        return 2
    name, fname = TEMPLATES[dtype]
    tdoc = Doc((REFS / fname).read_text(encoding="utf-8"))
    contract = build_contract(tdoc, dtype)
    errors = []
    err = errors.append

    # 1. 占位符 / 禁写内容（围栏外）
    for n, raw in enumerate(doc.lines, 1):
        if n in doc.fenced:
            continue
        for pat, why in PLACEHOLDERS + FORBIDDEN:
            if re.search(pat, raw):
                err(f"第 {n} 行：{why}")
                break
        else:
            m = VAGUE.search(raw)
            if m:
                err(f"第 {n} 行：模糊表述「{m.group(0)}」，改写为具体数值、可判定条件或确切键名；未决事项写入待确认事项表")

    # 2. 头部字段
    hdr_vals = {}
    limit = doc.heads[1][2] if len(doc.heads) > 1 else len(doc.lines) + 1
    for n in range(1, limit):
        m = re.match(r"^- ([^：]+)：(.*)$", doc.lines[n - 1])
        if m:
            hdr_vals[m.group(1)] = (m.group(2).strip(), n)
    required_headers = HEADER_KEYS + ["目标版本"] if dtype == "103" else HEADER_KEYS
    for k in required_headers:
        if k not in hdr_vals:
            err(f"头部缺少字段「{k}」（格式：- {k}：值）")
        elif not hdr_vals[k][0]:
            err(f"第 {hdr_vals[k][1]} 行：头部字段「{k}」为空")
    if "编制日期" in hdr_vals and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", hdr_vals["编制日期"][0]):
        err(f"第 {hdr_vals['编制日期'][1]} 行：编制日期须为 YYYY-MM-DD 的真实日期")
    if "文档版本" in hdr_vals and not re.fullmatch(r"V\d+\.\d+", hdr_vals["文档版本"][0]):
        err(f"第 {hdr_vals['文档版本'][1]} 行：文档版本须形如 V1.0")

    # 3. H1 序列固定
    doc_h1 = [t for lv, t, _ in doc.heads if lv == 1]
    if doc_h1 != contract["h1"]:
        missing = [t for t in contract["h1"] if t not in doc_h1]
        extra = [t for t in doc_h1 if t not in contract["h1"]]
        if missing:
            err("缺少一级章节：" + "、".join(missing))
        if extra:
            err("非模板一级章节：" + "、".join(extra))
        if not missing and not extra:
            err("一级章节顺序与模板不一致")

    # 4. H2 序列
    mod_re = re.compile(r"^2\.(\d+) .+（模块编号：.+）$")
    t_h2 = list(contract["h2"])
    d_h2 = [(i, t) for i, (lv, t, _) in enumerate(doc.heads) if lv == 2]
    modules = []
    if dtype == "103":
        t_mod = next(t for t in t_h2 if t.startswith("2.1 "))
        t_h2_rest = [t for t in t_h2 if t != t_mod]
        d_rest = []
        for i, t in d_h2:
            m = mod_re.match(t)
            if m:
                modules.append((i, t, int(m.group(1))))
            else:
                d_rest.append(t)
        if not modules:
            err("第 2 章至少需要一个形如“## 2.1 <模块名>设计说明（模块编号：<编号>）”的模块小节")
        elif [m[2] for m in modules] != list(range(1, len(modules) + 1)):
            err("第 2 章模块小节编号须从 2.1 起连续递增")
        # 模块小节必须出现在第 3 章之前
        if d_rest != t_h2_rest:
            _cmp_titles(err, t_h2_rest, d_rest, "二级章节")
        t_mod_h3 = contract["h3"][t_mod]
    else:
        d_rest = [t for _, t in d_h2]
        if d_rest != t_h2:
            _cmp_titles(err, t_h2, d_rest, "二级章节")

    # 5. H3 规则
    idx_of_h2 = {t: i for i, t in d_h2}
    for i, t in d_h2:
        kids = [doc.heads[j][1] for j in doc.children(i)]
        if dtype == "103" and mod_re.match(t):
            k = int(mod_re.match(t).group(1))
            want = [re.sub(r"^2\.1\.", f"2.{k}.", x) for x in t_mod_h3]
            it = iter(want)
            if not all(x in it for x in kids):
                err(f"「{t}」：小节须按模板顺序且标题固定（2.{k}.1～2.{k}.11），不得改名或乱序")
            for x in want:
                if "（可选）" not in x and x not in kids:
                    err(f"「{t}」：缺少必备小节「{x}」")
            continue
        tmpl_kids = contract["h3"].get(t)
        if tmpl_kids is None:
            continue
        if any("【" in x for x in tmpl_kids):      # 可重复的小节（模块 / 流程）
            sec = (LEAD_NUM.match(t) or [None, ""])[1]
            if not kids:
                err(f"「{t}」：至少需要一个 {sec}.1 起的小节")
            else:
                nums = [(LEAD_NUM.match(x) or [None, ""])[1] for x in kids]
                if nums != [f"{sec}.{n}" for n in range(1, len(kids) + 1)]:
                    err(f"「{t}」：小节编号须为 {sec}.1 起连续递增，且标题以编号开头")
        elif kids != tmpl_kids:
            _cmp_titles(err, tmpl_kids, kids, f"「{t}」的三级章节")

    # 6. “不涉及”权限、空章节
    for i, (lv, t, ln) in enumerate(doc.heads):
        if lv not in (2, 3):
            continue
        own = doc.body(i)
        has_kids = bool(doc.children(i))
        if is_na(own):
            if not na_allowed(t, dtype):
                err(f"第 {ln} 行：「{t}」不属于可选章节，不得写“不涉及”")
            elif len(na_reason(own)) < 2:
                err(f"第 {ln} 行：“不涉及”须写成“不涉及：<依据>”，依据不得为空")
        elif not has_kids and not any(s.strip() for _, s in own):
            err(f"第 {ln} 行：「{t}」内容为空")

    # 7. 固定文本：说明
    def sect_lines(d, title):
        for i, (lv, t, _) in enumerate(d.heads):
            if lv == 1 and t == title:
                return [s.strip() for _, s in d.body(i) if s.strip()]
        return None
    for sec in ("说明", "目录"):
        a, b = sect_lines(doc, sec), sect_lines(tdoc, sec)
        if a is not None and a != b:
            err(f"「{sec}」章为固定文本，须与模板一致")
    # 8. 表格：表头固定、至少一行数据、无空单元格
    def check_tables(owner_idx, tmpl_hdrs, label):
        own_all = doc.tables(doc.body(owner_idx, include_children=True))
        have = {h: (data, ln) for h, data, ln in own_all}
        for h in tmpl_hdrs:
            if h not in have:
                err(f"{label}：缺少模板表格（表头：{' | '.join(h)}）；表头不得增删或改名")
        for h, data, ln in own_all:
            if h in tmpl_hdrs:
                if not data:
                    err(f"第 {ln} 行：表格「{' | '.join(h)}」没有数据行（无内容写一行“无”）")
                for r in data:
                    if len(r) != len(h):
                        err(f"第 {ln} 行：表格「{' | '.join(h)}」存在列数不符的行")
                        break
                    if any(c == "" for c in r):
                        err(f"第 {ln} 行：表格「{' | '.join(h)}」存在空单元格（无内容写“无”或“不涉及”）")
                        break

    # 模板表头按归属标题归并（H3 优先；可重复小节及 H2 直属表归到所在 H2）
    t_owner = {}
    cur_h2 = None
    for i, (lv, t, _) in enumerate(tdoc.heads):
        if lv == 1:
            cur_h2 = None
            owner = ("H1", t)
        elif lv == 2:
            cur_h2 = t
            owner = ("H2", t)
        else:
            owner = ("H3", cur_h2, t) if "【" not in t else ("H2", cur_h2)
        for hdr, _d, _ln in tdoc.tables(tdoc.body(i)):
            t_owner.setdefault(owner, []).append(hdr)

    d_by_title = {}
    for i, (lv, t, _) in enumerate(doc.heads):
        d_by_title.setdefault((lv, t), i)
    for owner, hdrs in t_owner.items():
        if owner[0] == "H1":
            i = d_by_title.get((1, owner[1]))
            if i is not None:
                check_tables(i, hdrs, f"「{owner[1]}」")
        elif owner[0] == "H2":
            t_title = owner[1]
            if dtype == "103" and t_title.startswith("2.1 "):
                targets = [(i, t) for i, t, _ in modules]
            else:
                targets = [(d_by_title[(2, t_title)], t_title)] if (2, t_title) in d_by_title else []
            for i, t in targets:
                if not is_na(doc.body(i)):
                    check_tables(i, hdrs, f"「{t}」")
        else:
            _, t2, t3 = owner
            if dtype == "103" and t2.startswith("2.1 "):
                for mi, mt, k in modules:
                    want = re.sub(r"^2\.1\.", f"2.{k}.", t3)
                    for j in doc.children(mi):
                        if doc.heads[j][1] == want and not is_na(doc.body(j)):
                            check_tables(j, hdrs, f"「{want}」")
            else:
                i = d_by_title.get((3, t3))
                if i is not None and not is_na(doc.body(i)):
                    check_tables(i, hdrs, f"「{t3}」")

    # 9. 修改记录：至少一行、表内无空行、版本不重复、末行版本等于头部文档版本（DES-A-03）
    rec = d_by_title.get((1, "文档修改记录"))
    if rec is not None:
        tb = doc.tables(doc.body(rec))
        if not tb or not tb[0][1]:
            err("「文档修改记录」至少需要一行修订记录")
        else:
            if len(tb) > 1:
                err("「文档修改记录」表内不得有空行（空行会截断表格）")
            versions = [r[0] for r in tb[0][1] if r and r[0]]
            dup = sorted({v for v in versions if versions.count(v) > 1})
            if dup:
                err("「文档修改记录」版本号重复：" + "、".join(dup) + "（修订须在表末追加新版本行）")
            head_ver = hdr_vals.get("文档版本", ("", 0))[0]
            if head_ver and versions and versions[-1] != head_ver:
                err(f"「文档修改记录」末行版本 {versions[-1]} 与头部文档版本 {head_ver} 不一致")

    # 10. 详细设计 2.k.9 限制条件：模板列出的每一类都要保留且有内容
    if dtype == "103":
        t_idx = next((i for i, (lv, t, _) in enumerate(tdoc.heads) if lv == 3 and t.startswith("2.1.9 ")), None)
        labels = [m.group(1) for _, s in tdoc.body(t_idx) if (m := LIMIT_LABEL.match(s.strip()))] if t_idx is not None else []
        for mi, mt, k in modules:
            for j in doc.children(mi):
                if not doc.heads[j][1].startswith(f"2.{k}.9 "):
                    continue
                have = {m.group(1): m.group(2).strip() for _, s in doc.body(j) if (m := LIMIT_LABEL.match(s.strip()))}
                for label in labels:
                    if label not in have:
                        err(f"「{doc.heads[j][1]}」：缺少限制条件条目「- **{label}：**」（不适用时写“不涉及：<依据>”）")
                    elif not have[label]:
                        err(f"「{doc.heads[j][1]}」：限制条件「{label}」内容为空")

    # 11. 交叉引用可解析（DES-L-05）：§章节号、错误编号 E-xxx、待确认编号 Qxxx 须指向真实位置
    head_nums = {m.group(1) for _, t, _ in doc.heads if (m := LEAD_NUM.match(t))}
    err_codes, q_codes = set(), set()
    for hdr, data, _ln in doc.tables(list(enumerate(doc.lines, 1))):
        col = hdr.index("错误编号") if "错误编号" in hdr else None
        for r in data:
            if col is not None and col < len(r):
                err_codes.add(r[col])
            if r and re.fullmatch(r"Q\d{3}", r[0]):
                q_codes.add(r[0])
    reported = set()
    for n, raw in enumerate(doc.lines, 1):
        refs = []
        if n not in doc.fenced:
            refs += [(f"§{m.group(1)}", m.group(1) in head_nums, "指向的章节不存在") for m in SECTION_REF.finditer(raw)]
        refs += [(m.group(0), m.group(0) in err_codes, "未在含“错误编号”列的出错信息表中定义") for m in ERROR_REF.finditer(raw)]
        refs += [(m.group(0), m.group(0) in q_codes, "未在待确认事项表中定义") for m in QUESTION_REF.finditer(raw)]
        for token, ok, why in refs:
            if not ok and token not in reported:
                reported.add(token)
                err(f"第 {n} 行：引用 {token} {why}")

    if errors:
        print(f"{name}（{dtype}）格式校验未通过，共 {len(errors)} 处：")
        for e in errors:
            print("  -", e)
        return 1
    # 12. 阻塞待确认
    blocked = []
    for n, raw in enumerate(doc.lines, 1):
        if n in doc.fenced:
            continue
        if raw.strip().startswith("|") and any(BLOCKING in c for c in split_row(raw)):
            blocked.append(n)
    if blocked:
        print(f"{name}（{dtype}）格式通过，但第 {', '.join(map(str, blocked))} 行存在“{BLOCKING}”，设计待确认，不得回填或建单")
        return 3
    print(f"{name}（{dtype}）格式校验通过")
    return 0


def _cmp_titles(err, want, got, label):
    missing = [t for t in want if t not in got]
    extra = [t for t in got if t not in want]
    if missing:
        err(f"{label}缺少：" + "、".join(missing))
    if extra:
        err(f"{label}非模板章节（章节不得增删、改名）：" + "、".join(extra))
    if not missing and not extra:
        err(f"{label}顺序与模板不一致")


if __name__ == "__main__":
    sys.exit(main())
