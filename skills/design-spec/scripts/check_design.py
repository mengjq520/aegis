#!/usr/bin/env python3
"""校验 technical-design.md 是否符合固定设计模板（以 references/ 下的模板为唯一契约）。

用法: python3 check_design.py <technical-design.md> [--type 102|103|106] [--allow-draft]
  不带 --type 时按文档标题自动识别：概要设计说明书=102、详细设计说明书=103、架构设计说明书=106。
  --allow-draft：允许设计状态为「草稿」时返回 0（仅用于草稿自检，默认返回 3 拦截未定稿回填）。
退出码:
  0 通过
  1 格式错误（按输出逐条修正后重跑）
  2 文件不可读或设计类型无法识别
  3 格式通过，但存在“待确认（阻塞）”或设计状态为“草稿”，不得回填或建单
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
HEADER_KEYS = ["项目名称", "需求编号", "设计任务", "设计类型", "目标版本", "上游依据", "文档版本", "设计状态", "编制日期"]
VALID_DESIGN_STATUS = {"草稿", "待确认（阻塞）", "可实施"}
BASELINE_KEY_BY_TYPE = {"102": "代码基线", "103": "代码基线", "106": "架构基线"}
TYPE_LABELS = {"102": "102 概要设计", "103": "103 详细设计", "106": "106 架构设计"}
NA_BY_TITLE = ("（可选）", "（适用时）")
NA_EXTRA = {"102": {"6.1"}, "106": {"8.4"}}  # 标题未标可选、但模板明示可写“不涉及”的章节
BLOCKING = "待确认（阻塞）"
BLOCKING_RE = re.compile(r"待确认[（(]阻塞[）)]")
COL0_ID_RULES = {
    "修改编号": "CHG",
    "决策编号": "ADR",
    "用例编号": "TC",
    "错误编号": "EX",
    "验证编号": "AT",
    "风险编号": "RISK",
    "待确认编号": "Q",
}
PLACEHOLDERS = [
    (r"【[^】]*】", "未替换的填写占位符"),
    (r"\bTBD\b", "TBD"),
    (r"待补", "待补"),
    (r"^> 填写说明", "未删除的填写说明"),
    (r"YYYY-MM-DD", "未替换的日期占位"),
]
FORBIDDEN = [
    (r"^锚点 ", "锚点行已取消"),
    (r"\[已核实[^\]]*\]", "“已核实”标签不写入设计文档，直接写证据；仅保留 [推断]"),
    (r"[\[（(]码:[^\]）)]*[\]）)]", "旧版 [码:...] 标记已取消，请直接写完整仓库相对路径及行号"),
    (r"流程运行|real_workload|download_attachment|OAuth|task-handoff|recovery_manifest|复跑", "运行记录不得写入设计文档"),
    (r"^# 模板版本信息\s*$", "模板管理元信息不属于设计交付内容"),
    (r"^（使用 Markdown 编辑器或文档工具自动生成目录）\s*$", "目录生成提示不属于设计交付内容"),
]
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

    def tables_with_lines(self, rows):
        """rows: [(行号, 文本)]；返回 [(表头单元格元组, [(行号, 数据行单元格列表)], 起始行号)]。围栏内跳过。"""
        out, cur = [], []
        for n, s in rows + [(0, "")]:
            if n in self.fenced:
                continue
            if s.strip().startswith("|"):
                cur.append((n, s))
                continue
            if cur:
                hdr = split_row(cur[0][1])
                data = [(ln, split_row(t)) for ln, t in cur[1:] if not is_sep(t)]
                out.append((tuple(hdr), data, cur[0][0]))
                cur = []
        return out

    def tables(self, rows):
        """rows: [(行号, 文本)]；返回 [(表头单元格元组, [数据行单元格列表], 起始行号)]。围栏内跳过。"""
        return [(hdr, [r for _, r in data], ln) for hdr, data, ln in self.tables_with_lines(rows)]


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
    allow_draft = False
    if "--allow-draft" in args:
        allow_draft = True
        args.remove("--allow-draft")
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
    errors, warns = [], []
    err = errors.append

    # 1. 占位符 / 禁写内容（围栏外）
    for n, raw in enumerate(doc.lines, 1):
        if n in doc.fenced:
            continue
        for pat, why in PLACEHOLDERS + FORBIDDEN:
            if re.search(pat, raw):
                err(f"第 {n} 行：{why}")
                break

    # 2. 头部字段：只保留任务和设计基线所需元数据
    hdr_vals = {}
    limit = doc.heads[1][2] if len(doc.heads) > 1 else len(doc.lines) + 1
    accepted_header_keys = set(HEADER_KEYS) | set(BASELINE_KEY_BY_TYPE.values())
    for n in range(1, limit):
        m = re.match(r"^- ([^：:]+)[：:](.*)$", doc.lines[n - 1])
        if m and m.group(1).strip() in accepted_header_keys:
            key = m.group(1).strip()
            if key in hdr_vals:
                err(f"第 {n} 行：头部字段「{key}」重复")
            hdr_vals[key] = (m.group(2).strip(), n)
    required_header_keys = HEADER_KEYS + [BASELINE_KEY_BY_TYPE[dtype]]
    for k in required_header_keys:
        if k not in hdr_vals:
            err(f"头部缺少字段「{k}」（格式：- {k}：值）")
        elif not hdr_vals[k][0]:
            err(f"第 {hdr_vals[k][1]} 行：头部字段「{k}」为空")
    for unused_key in set(BASELINE_KEY_BY_TYPE.values()) - {BASELINE_KEY_BY_TYPE[dtype]}:
        if unused_key in hdr_vals:
            err(f"当前设计类型不应填写「{unused_key}」，应填写「{BASELINE_KEY_BY_TYPE[dtype]}」")
    if "设计类型" in hdr_vals and hdr_vals["设计类型"][0] != TYPE_LABELS[dtype]:
        err(f"头部设计类型应为「{TYPE_LABELS[dtype]}」")
    if "设计状态" in hdr_vals and hdr_vals["设计状态"][0] not in VALID_DESIGN_STATUS:
        err(f"第 {hdr_vals['设计状态'][1]} 行：设计状态应为「草稿」「待确认（阻塞）」或「可实施」")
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
    t_h2 = list(contract["h2"])
    d_h2 = [(i, t) for i, (lv, t, _) in enumerate(doc.heads) if lv == 2]
    d_rest = [t for _, t in d_h2]
    if d_rest != t_h2:
        _cmp_titles(err, t_h2, d_rest, "二级章节")

    # 5. H3 规则
    idx_of_h2 = {t: i for i, t in d_h2}
    chg_in_h3 = []
    chg_h3_re = re.compile(r"^CHG-(\d{3})[：:].+$")
    for i, t in d_h2:
        kids_idx = doc.children(i)
        kids = [doc.heads[j][1] for j in kids_idx]
        if dtype == "103" and t == "2. 怎么改":
            if not kids_idx:
                err("「2. 怎么改」：至少需要一个形如“### CHG-001：<改动标题>”的小节")
            else:
                chg_nums = []
                for j in kids_idx:
                    t3 = doc.heads[j][1]
                    m = chg_h3_re.match(t3)
                    if not m:
                        err(f"第 {doc.heads[j][2]} 行：「{t3}」标题须形如“### CHG-001：<改动标题>”")
                        continue
                    chg_id = f"CHG-{m.group(1)}"
                    chg_nums.append(int(m.group(1)))
                    chg_in_h3.append(chg_id)
                    has_code_fence = False
                    in_fence = False
                    for _ln, raw in doc.body(j):
                        s = raw.strip()
                        if s.startswith("```"):
                            if not in_fence:
                                in_fence = True
                                if s[3:].strip().lower() != "mermaid":
                                    has_code_fence = True
                                    break
                            else:
                                in_fence = False
                    if not has_code_fence:
                        err(f"「{t3}」：必须提供非 mermaid 的代码/伪代码 diff 对照块（如 ```diff），禁止仅用散文描述改法")
                if chg_nums and chg_nums != list(range(1, len(chg_nums) + 1)):
                    err("「2. 怎么改」：CHG 小节编号须从 CHG-001 起连续递增")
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
                return [s.strip() for _, s in d.body(i) if s.strip() and not s.strip().startswith("> 填写说明")]
        return None
    for sec in ("说明",):
        a, b = sect_lines(doc, sec), sect_lines(tdoc, sec)
        if a is not None and a != b:
            err(f"「{sec}」章为固定文本，须与模板一致")

    # 8. 表格：103 禁止使用表格；102/106 表头固定、至少一行数据、无空单元格、相邻表必有引导标题
    all_doc_tables = doc.tables_with_lines([(n, raw) for n, raw in enumerate(doc.lines, 1)])
    d_by_title = {}
    for i, (lv, t, _) in enumerate(doc.heads):
        d_by_title.setdefault((lv, t), i)

    if dtype == "103":
        for _hdr, _data, ln in all_doc_tables:
            err(f"第 {ln} 行：103 详细设计采用无表格格式，不得使用 Markdown 表格，请改用列表与代码块")
    else:
        for _hdr, _data, ln in all_doc_tables:
            k = ln - 2
            while k >= 0:
                raw_prev = doc.lines[k].strip()
                if (k + 1) in doc.fenced or not raw_prev or raw_prev.startswith("> 填写说明"):
                    k -= 1
                    continue
                break
            if k >= 0 and doc.lines[k].strip().startswith("|"):
                err(f"第 {ln} 行：表格缺少上方标题/引导说明，不得与上一张表直接相邻")

        def check_tables(owner_idx, tmpl_specs, label, allow_multi=False):
            own_all = doc.tables(doc.body(owner_idx, include_children=True))
            have_map = {}
            for h, data, ln in own_all:
                have_map.setdefault(h, []).append((data, ln))
            for h, optional in tmpl_specs:
                if h not in have_map:
                    if not optional:
                        err(f"{label}：缺少模板表格（表头：{' | '.join(h)}）；表头不得增删或改名")
                    continue
                entries = have_map[h]
                if not allow_multi and len(entries) > 1:
                    err(f"{label}：表格「{' | '.join(h)}」重复出现 {len(entries)} 次")
                for data, ln in entries:
                    if not data:
                        err(f"第 {ln} 行：表格「{' | '.join(h)}」没有数据行（无内容写一行“无”）")
                    for r in data:
                        if len(r) != len(h):
                            err(f"第 {ln} 行：表格「{' | '.join(h)}」存在列数不符的行")
                            break
                        if any(c == "" for c in r):
                            err(f"第 {ln} 行：表格「{' | '.join(h)}」存在空单元格（无内容写“无”或“不涉及”）")
                            break

        # 模板表头按归属标题归并（H3 优先；可重复小节及 H2 直属表归到所在 H2），识别可选子表
        t_owner = {}
        repeatable_h2 = set()
        cur_h2 = None
        for i, (lv, t, head_ln) in enumerate(tdoc.heads):
            if lv == 1:
                cur_h2 = None
                owner = ("H1", t)
            elif lv == 2:
                cur_h2 = t
                owner = ("H2", t)
            else:
                if "【" in t and cur_h2:
                    repeatable_h2.add(cur_h2)
                    owner = ("H2", cur_h2)
                else:
                    owner = ("H3", cur_h2, t)
            for hdr, _d, tbl_ln in tdoc.tables(tdoc.body(i)):
                k = tbl_ln - 2
                while k >= head_ln:
                    raw_prev = tdoc.lines[k].strip()
                    if (k + 1) in tdoc.fenced or not raw_prev or raw_prev.startswith("> 填写说明"):
                        k -= 1
                        continue
                    break
                prev_line = tdoc.lines[k].strip() if k >= head_ln else ""
                is_opt = bool(re.search(r"（(?:可选|适用时|[^）]*时(?:填写)?)）", prev_line))
                t_owner.setdefault(owner, []).append((hdr, is_opt))

        for owner, specs in t_owner.items():
            if owner[0] == "H1":
                i = d_by_title.get((1, owner[1]))
                if i is not None:
                    check_tables(i, specs, f"「{owner[1]}」")
            elif owner[0] == "H2":
                t_title = owner[1]
                targets = [(d_by_title[(2, t_title)], t_title)] if (2, t_title) in d_by_title else []
                for i, t in targets:
                    if not is_na(doc.body(i)):
                        check_tables(i, specs, f"「{t}」", allow_multi=(t_title in repeatable_h2))
            else:
                _, t2, t3 = owner
                i = d_by_title.get((3, t3))
                if i is not None and not is_na(doc.body(i)):
                    check_tables(i, specs, f"「{t3}」")

    # 9. 设计编号格式与唯一性、列头前缀约束及 103 路径省略检查
    id_patterns = {
        "ADR": re.compile(r"^ADR-\d{3}$"),
        "CHG": re.compile(r"^CHG-\d{3}$"),
        "EX": re.compile(r"^EX-\d{3}$"),
        "TC": re.compile(r"^TC-\d{3}$"),
        "AT": re.compile(r"^AT-\d{3}$"),
        "Q": re.compile(r"^Q-\d{3}$"),
        "RISK": re.compile(r"^RISK-\d{3}$"),
    }
    seen_ids = set()
    invalid_id_lines = set()
    for n, raw in enumerate(doc.lines, 1):
        if n in doc.fenced or not raw.strip().startswith("|") or is_sep(raw):
            continue
        cells = split_row(raw)
        if not cells:
            continue
        value = cells[0]
        prefix = next((p for p in id_patterns if value.startswith(p + "-")), None)
        if prefix:
            if not id_patterns[prefix].fullmatch(value):
                err(f"第 {n} 行：编号格式错误「{value}」，应为 {prefix}-001")
                invalid_id_lines.add(n)
            elif value in seen_ids:
                err(f"编号重复：{value}")
            seen_ids.add(value)

    for hdr, rows_with_ln, _ln in all_doc_tables:
        if hdr and hdr[0] in COL0_ID_RULES:
            want_prefix = COL0_ID_RULES[hdr[0]]
            pat = id_patterns[want_prefix]
            for row_ln, cells in rows_with_ln:
                if not cells or row_ln in invalid_id_lines:
                    continue
                val = cells[0]
                if hdr[0] == "待确认编号" and val == "无":
                    continue
                if not pat.fullmatch(val):
                    err(f"第 {row_ln} 行：{hdr[0]}「{val}」不符合 {want_prefix}-001 规范（禁止自造编号前缀）")
        if dtype == "103" and "精确对象（仓库/相对路径#类.方法:行号）" in hdr:
            obj_idx = hdr.index("精确对象（仓库/相对路径#类.方法:行号）")
            for row_ln, cells in rows_with_ln:
                if obj_idx < len(cells) and ".../" in cells[obj_idx]:
                    err(f"第 {row_ln} 行：精确对象禁止使用 .../ 省略路径，请写仓库内完整相对路径")

    if dtype == "103":
        list_id_re = re.compile(r"^\s*- \*\*([A-Z]+-\d*)\*\*")
        chg_in_list = []
        q_seen = set()
        tc_seen = set()

        idx_1 = idx_of_h2.get("1. 改什么")
        if idx_1 is not None:
            for ln, raw in doc.body(idx_1):
                if ln in doc.fenced:
                    continue
                m = list_id_re.match(raw)
                if not m:
                    continue
                val = m.group(1)
                if val.startswith("CHG-"):
                    if not id_patterns["CHG"].fullmatch(val):
                        err(f"第 {ln} 行：编号格式错误「{val}」，应为 CHG-001")
                    elif val in chg_in_list:
                        err(f"编号重复：{val}")
                    else:
                        chg_in_list.append(val)
                elif val.startswith("Q-"):
                    if not id_patterns["Q"].fullmatch(val):
                        err(f"第 {ln} 行：编号格式错误「{val}」，应为 Q-001")
                    elif val in q_seen:
                        err(f"编号重复：{val}")
                    q_seen.add(val)
                else:
                    err(f"第 {ln} 行：「1. 改什么」不允许自造编号前缀「{val}」，仅允许 CHG-001 或 Q-001")
            if not chg_in_list:
                err("「1. 改什么」：改动清单至少需要一条 CHG-001 项")

        if chg_in_list and chg_in_h3:
            missing_h3 = [c for c in chg_in_list if c not in chg_in_h3]
            extra_h3 = [c for c in chg_in_h3 if c not in chg_in_list]
            if missing_h3:
                err("「2. 怎么改」缺少与「1. 改什么」对应的改动小节：" + "、".join(missing_h3))
            if extra_h3:
                err("「2. 怎么改」存在未在「1. 改什么」登记的改动小节：" + "、".join(extra_h3))

        idx_4 = idx_of_h2.get("4. 怎么证明改对了")
        if idx_4 is not None:
            for ln, raw in doc.body(idx_4):
                if ln in doc.fenced:
                    continue
                m = list_id_re.match(raw)
                if not m:
                    continue
                val = m.group(1)
                if not id_patterns["TC"].fullmatch(val):
                    err(f"第 {ln} 行：「4. 怎么证明改对了」编号「{val}」不符合 TC-001 规范（禁止自造编号前缀）")
                elif val in tc_seen:
                    err(f"编号重复：{val}")
                tc_seen.add(val)
            if not tc_seen:
                err("「4. 怎么证明改对了」：至少需要一条 TC-001 验证项")

        for n, raw in enumerate(doc.lines, 1):
            if n in doc.fenced:
                continue
            if ".../" in raw and ("精确位置" in raw or "已核源码" in raw or re.match(r"^\s*- \*\*CHG-", raw)):
                err(f"第 {n} 行：禁止使用 .../ 省略路径，请写仓库内完整相对路径")

    # 10. 修改记录至少一行
    rec = d_by_title.get((1, "文档修改记录"))
    if rec is not None:
        tb = doc.tables(doc.body(rec))
        if not tb or not tb[0][1]:
            err("「文档修改记录」至少需要一行修订记录")

    # 11. 阻塞待确认（全角/半角兼容，仅检查数据行/正文列表不误伤表头）、置信度标注汇总与设计状态门禁
    blocked = []
    default_adopted = []
    data_row_lines = set()
    for _hdr, rows_with_ln, _ln in all_doc_tables:
        for row_ln, cells in rows_with_ln:
            data_row_lines.add(row_ln)
            if any(BLOCKING_RE.search(c) for c in cells):
                blocked.append(row_ln)
            if any("默认采用" in c for c in cells):
                default_adopted.append(row_ln)

    unlocated = []
    inferred = []
    for n, raw in enumerate(doc.lines, 1):
        if n in doc.fenced or raw.strip().startswith("> 填写说明"):
            continue
        if raw.strip().startswith("|") and n not in data_row_lines:
            continue
        if dtype == "103" and n >= limit:
            if BLOCKING_RE.search(raw):
                blocked.append(n)
            if "默认采用" in raw:
                default_adopted.append(n)
        if "[待定位]" in raw:
            unlocated.append(n)
        if "[推断]" in raw:
            inferred.append(n)

    status_val = hdr_vals.get("设计状态", ("", 0))[0]
    if status_val == "可实施" and blocked:
        err(f"第 {hdr_vals['设计状态'][1]} 行：头部设计状态为「可实施」，但正文存在阻塞待确认项，须改为「待确认（阻塞）」")
    if status_val == "可实施" and unlocated:
        err(f"第 {hdr_vals['设计状态'][1]} 行：头部设计状态为「可实施」，但正文存在 [待定位]（第 {', '.join(map(str, unlocated))} 行），须补齐定位或改为「待确认（阻塞）」")

    if unlocated:
        warns.append(f"人工复核提示：正文含 {len(unlocated)} 处 [待定位]（第 {', '.join(map(str, unlocated))} 行）")
    if inferred:
        warns.append(f"人工复核提示：正文含 {len(inferred)} 处 [推断]（第 {', '.join(map(str, inferred))} 行）")
    if default_adopted:
        warns.append(f"人工复核提示：表格含 {len(default_adopted)} 处「默认采用」（第 {', '.join(map(str, default_adopted))} 行），请核对是否应为阻塞项")

    if errors:
        print(f"{name}（{dtype}）格式校验未通过，共 {len(errors)} 处：")
        for e in errors:
            print("  -", e)
        for w in warns:
            print("  ·", w)
        return 1
    for w in warns:
        print(w)
    if blocked or status_val == BLOCKING:
        where = f"第 {', '.join(map(str, blocked))} 行" if blocked else "头部设计状态"
        print(f"{name}（{dtype}）格式通过，但{where}存在“{BLOCKING}”，设计待确认，不得回填或建单")
        return 3
    if status_val == "草稿" and not allow_draft:
        print(f"{name}（{dtype}）格式通过，但设计状态为「草稿」，尚未定稿，不得回填或建单（草稿自检可加 --allow-draft）")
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
