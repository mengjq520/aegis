#!/usr/bin/env python3
"""校验 requirements.md 是否符合固定模板，并在 --exit-gate 模式下核验需求准出门禁（对齐设计 G0 准入）。

用法: python3 check_requirements.py [--exit-gate] <requirements.md>
退出码:
  0 校验通过（--exit-gate 下如有“默认采用”项会额外输出 DEFAULT_ADOPTED 提示行；不证明业务真实性）
  1 格式错误或准出硬门禁未达标（按输出逐条修正后重跑）
  2 文件不可读或参数错误
  3 格式通过，但第 12 章存在“待确认（阻塞）”，需求待确认，不得准出、关闭任务或建单
"""
import re
import sys
from pathlib import Path

SECTIONS = [
    (1, "背景与目标"),
    (2, "需求来源与附件核验"),
    (3, "范围与非目标"),
    (4, "业务需求"),
    (5, "功能需求"),
    (6, "数据需求"),
    (7, "接口需求"),
    (8, "非功能需求"),
    (9, "异常及边界场景"),
    (10, "现状与证据"),
    (11, "验收标准"),
    (12, "待确认问题与默认采用"),
    (13, "设计类型建议"),
]
CONDITIONAL = {6, 7, 8}
HEADER_KEYS = ["需求编号", "目标版本", "客户", "更新时间"]
Q_STATUS = {"待确认（阻塞）", "已确认", "默认采用"}
ID_FORMATS = {"BR": r"BR-\d{3}", "FR": r"FR-\d{3}", "EX": r"EX-\d{3}", "API": r"API-\d{3}"}
ID_SECTIONS = {4, 5, 7, 9}
PLACEHOLDERS = [
    (r"【(填写|请|待|示例)[^】]*】", "占位符"),
    (r"\bTBD\b", "TBD"),
    (r"待补", "待补"),
    (r"^> 填写说明", "未删除的填写说明"),
]
FORBIDDEN = [
    (r"^锚点 ", "锚点行已取消"),
    (r"\[已核实[^\]]*\]", "“已核实”标签已取消，直接写证据；仅保留 [推断]"),
    (r"同时挂在", "客户行只写客户名称，不写其他版本"),
    (r"（类型 ?\d+[，,]\s*状态", "任务类型与状态已取消，只写任务编号"),
    (r"流程运行|real_workload|download_attachment|OAuth|task-handoff|复跑", "运行记录不得写入 requirements.md"),
    (r"\bget_file_download_url\b|直接访问.{0,20}返回空内容", "图片取址和下载诊断不得写入需求文档；直接查看原需求页或读取完整图片原址"),
]
VAGUE = re.compile(r"适当|尽量|必要时|大量|视情况|优化算法|按规则计算|满足业务需求|相关配置|等参数")
FIN_CALC_KEYWORDS = re.compile(r"金额|净值|份额|汇率|费率|利率|折算|分摊")
PRECISION_CUES = re.compile(
    r"小数|位数|\d+\s*位|精度|DECIMAL|四舍五入|截断|向上取整|向下取整|HALF_UP|舍入|尾差|取整|保留到[分角元]|精确到[分角元]",
    re.I,
)
PERF_KEYWORDS = re.compile(r"性能|响应|耗时|延迟|时延|并发|吞吐|TPS|QPS|批处理", re.I)
QUANTIFIED_METRIC = re.compile(
    r"(?:\d+(?:\.\d+)?\s*(?:ms|s|秒|毫秒|分钟|min|小时|h|TPS|QPS|rps|并发|条|笔|行|万|MB|GB|%))"
    r"|(?:(?:<=|>=|<|>|≤|≥|=)\s*\d+)",
    re.I,
)


def split_row(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def is_separator(line):
    return re.fullmatch(r"\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?", line.strip()) is not None


def table_rows(body):
    rows, seen_header = [], False
    for line in body:
        s = line.strip()
        if not s.startswith("|") or is_separator(s):
            continue
        if not seen_header:
            seen_header = True
            continue
        rows.append(split_row(s))
    return rows


def parse(lines):
    header, sections, unknown = {}, {}, []
    current, in_fence = None, False
    for i, raw in enumerate(lines, 1):
        if raw.strip().startswith("```"):
            in_fence = not in_fence
        m = None if in_fence else re.match(r"^## (\d+)\. (.+?)\s*$", raw)
        other = None if in_fence else re.match(r"^## (?!\d+\. )(.+)$", raw)
        if m:
            current = int(m.group(1))
            if current in sections:
                unknown.append((i, f"重复章节 {current}"))
            sections.setdefault(current, {"title": m.group(2), "line": i, "body": []})
        elif other:
            unknown.append((i, other.group(1)))
            current = None
        elif current is None:
            km = re.match(r"^- ([^：:]+)[：:]\s*(.*)$", raw)
            if km:
                header.setdefault(km.group(1).strip(), (i, km.group(2).strip()))
        else:
            sections[current]["body"].append(raw)
    return header, sections, unknown


def main():
    args = list(sys.argv[1:])
    exit_gate = False
    if "--exit-gate" in args:
        exit_gate = True
        args.remove("--exit-gate")
    if len(args) != 1:
        print(__doc__)
        return 2
    try:
        text = Path(args[0]).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        print(f"ERROR 无法读取文件: {e}")
        return 2

    errors, blocked, default_adopted = [], [], []
    lines = text.split("\n")
    header, sections, unknown = parse(lines)

    if "\ufffd" in text:
        idx = next(i for i, l in enumerate(lines, 1) if "\ufffd" in l)
        errors.append(f"第 {idx} 行含乱码字符（编码损坏）")

    if not re.match(r"^# 需求澄清：\S+", lines[0] if lines else ""):
        errors.append("首行必须为 `# 需求澄清：<需求标题>`")
    elif re.match(r"^# 需求澄清：\s*T\d{6,}", lines[0]):
        errors.append("标题不写任务编号")

    for key in HEADER_KEYS:
        if key not in header:
            errors.append(f"头部缺少字段：{key}")
        elif not header[key][1]:
            errors.append(f"头部字段为空：{key}")
    if "需求分析任务" in header:
        errors.append(f"第 {header['需求分析任务'][0]} 行：“需求分析任务”字段已取消")
    if "文档状态" in header:
        errors.append(f"第 {header['文档状态'][0]} 行：“文档状态”字段已取消")
    if "更新时间" in header and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", header["更新时间"][1]):
        errors.append("更新时间格式须为 YYYY-MM-DD")

    for ln, title in unknown:
        errors.append(f"第 {ln} 行：非模板章节「{title}」（章节不得增删）")

    expected = {n for n, _ in SECTIONS}
    for n, title in SECTIONS:
        if n not in sections:
            errors.append(f"缺少章节：## {n}. {title}")
        elif sections[n]["title"] != title:
            errors.append(f"第 {sections[n]['line']} 行：章节 {n} 标题应为「{title}」，当前为「{sections[n]['title']}」")
    for n in sorted(set(sections) - expected):
        errors.append(f"第 {sections[n]['line']} 行：多余章节 {n}「{sections[n]['title']}」")
    known = [n for n in sorted(sections, key=lambda k: sections[k]["line"]) if n in expected]
    if known != sorted(known):
        errors.append("章节顺序错误")

    def body_of(n):
        return sections[n]["body"] if n in sections else []

    def body_text(n):
        return "\n".join(l for l in body_of(n) if l.strip() and not l.startswith("> 填写说明")).strip()

    for n, _ in SECTIONS:
        if n in sections and not body_text(n):
            errors.append(f"章节 {n} 内容为空（不涉及须写“不涉及：<依据>”，无内容写“无”）")

    for n in CONDITIONAL:
        t = body_text(n)
        if t.startswith("不涉及") and not re.match(r"^不涉及[：:]\s*\S+", t):
            errors.append(f"章节 {n}：写“不涉及”必须附一句依据，格式 `不涉及：<依据>`")

    if 10 in sections:
        baseline = re.search(r"^代码快照基线[：:]\s*(\S.*)$", body_text(10), re.M)
        if not baseline:
            errors.append("章节 10：缺少代码快照基线或不涉及/未取得依据")
        elif not (re.search(r"\b[0-9a-fA-F]{7,64}\b", baseline.group(1)) or re.match(r"(?:不涉及|未取得)[：:]\s*\S+", baseline.group(1))):
            errors.append("章节 10：基线须为实际提交 SHA 或不涉及/未取得及依据")
        for row in table_rows(body_of(10)):
            if len(row) < 2 or not row[1]:
                errors.append(f"章节 10：表格行缺少证据：{row[0][:40] if row else ''}")

    for n in ID_SECTIONS & set(sections):
        seen_ids = set()
        for row in table_rows(body_of(n)):
            first = row[0] if row else ""
            pm = re.match(r"^([A-Z]+)-", first)
            if pm and pm.group(1) in ID_FORMATS and not re.fullmatch(ID_FORMATS[pm.group(1)], first):
                errors.append(f"章节 {n}：编号格式不合规：{first}（应为 {ID_FORMATS[pm.group(1)]}）")
            if pm and pm.group(1) in ID_FORMATS:
                if first in seen_ids:
                    errors.append(f"章节 {n}：编号重复：{first}")
                seen_ids.add(first)

    if 11 in sections:
        defined = {r[0] for n in ID_SECTIONS for r in table_rows(body_of(n))
                   if r and any(re.fullmatch(p, r[0]) for p in ID_FORMATS.values())}
        ac_covered_refs = set()
        for row in table_rows(body_of(11)):
            if len(row) < 3:
                errors.append("章节 11：验收条件缺少对应编号列")
                continue
            if not row[1] or not row[2]:
                errors.append(f"章节 11：{row[0]} 缺少验收条件或对应编号")
            for ref in re.findall(r"\b(?:BR|FR|EX|API)-\d+\b", row[2]):
                ac_covered_refs.add(ref)
                if ref not in defined:
                    errors.append(f"章节 11：{row[0]} 引用了不存在的编号 {ref}")
        ids = [r[0] for r in table_rows(body_of(11)) if r]
        if not ids:
            errors.append("章节 11：至少需要一条验收标准")
        for a in ids:
            if not re.fullmatch(r"AC-\d+", a):
                errors.append(f"章节 11：验收编号不合规：{a}（应为 AC-\\d+）")
        if len(ids) != len(set(ids)):
            errors.append("章节 11：验收编号重复")
        if exit_gate and 5 in sections:
            defined_frs = [r[0] for r in table_rows(body_of(5)) if r and re.fullmatch(ID_FORMATS["FR"], r[0])]
            for fr in defined_frs:
                if fr not in ac_covered_refs:
                    errors.append(f"准出门禁（G0-B1/B5）：功能需求 {fr} 未被章节 11 任何验收标准（AC）覆盖")

    if 12 in sections:
        rows = table_rows(body_of(12))
        if not rows and body_text(12) != "无":
            errors.append("章节 12：没有问题时整章写“无”，有问题须使用表格")
        qids = []
        for r in rows:
            if len(r) != 5:
                errors.append(f"章节 12：表格须为 5 列（编号｜问题｜影响｜状态｜默认采用值及依据），行：{r[0] if r else ''}")
                continue
            qids.append(r[0])
            if not re.fullmatch(r"Q-\d+", r[0]):
                errors.append(f"章节 12：问题编号不合规：{r[0]}（应为 Q-\\d+）")
            if r[3] not in Q_STATUS:
                errors.append(f"章节 12：{r[0]} 状态「{r[3]}」不在允许集合 {sorted(Q_STATUS)}")
            elif r[3] == "待确认（阻塞）":
                blocked.append(f"{r[0]} {r[1][:40]}")
            elif r[3] in {"已确认", "默认采用"} and (not r[4] or r[4] in {"—", "-", "无"}):
                errors.append(f"章节 12：{r[0]} 为{r[3]}，必须填写裁决依据")
            elif r[3] == "默认采用":
                default_adopted.append(f"{r[0]} {r[1]} -> {r[4]}")
        if len(qids) != len(set(qids)):
            errors.append("章节 12：问题编号重复")

    if 13 in sections:
        sec13 = body_text(13)
        if exit_gate:
            if not re.search(r"\b(102|103|106)\b", sec13) or re.fullmatch(r"不涉及[：:]\s*\S.*", sec13):
                errors.append("准出门禁：章节 13 须明确选定下游设计类型 102/103/106，准出阶段不得写“不涉及”")
        elif not (re.search(r"\b(102|103|106)\b", sec13) or re.fullmatch(r"不涉及[：:]\s*\S.*", sec13)):
            errors.append("章节 13：须明确建议的设计类型 102/103/106")

    if exit_gate:
        biz_and_data = f"{body_text(4)}\n{body_text(6)}"
        if FIN_CALC_KEYWORDS.search(biz_and_data) and not PRECISION_CUES.search(biz_and_data):
            errors.append("准出门禁（G0-B3）：涉及金额/净值/份额/汇率/费率计算，但未在业务规则或数据需求中明确精度或舍入口径")
        sec8 = body_text(8)
        if sec8 and not sec8.startswith("不涉及") and PERF_KEYWORDS.search(sec8) and not QUANTIFIED_METRIC.search(sec8):
            errors.append("准出门禁（G0-B4）：章节 8 涉及性能/容量要求但缺少量化指标数值（量化指标唯一来源在需求文档）")

    in_fence = False
    for i, line in enumerate(lines, 1):
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if "[推断]" in line and re.search(r"图片(?:内容)?(?:未取得|未获取|未读取|无法读取)", line):
            errors.append(f"第 {i} 行：图片尚未读取，不得推断图片内容或对范围与验收的影响")
        for pat, msg in FORBIDDEN:
            if re.search(pat, line):
                errors.append(f"第 {i} 行：{msg}")
                break
        if i == 1:
            continue
        for pat, name in PLACEHOLDERS:
            if re.search(pat, line):
                errors.append(f"第 {i} 行：含{name}")
                break
        else:
            if exit_gate and not in_fence and not line.startswith("> "):
                vm = VAGUE.search(line)
                if vm:
                    errors.append(f"第 {i} 行：准出门禁（G0-B5）禁止模糊表述「{vm.group(0)}」，请改写为可判定的具体条件或数值")

    for e in errors:
        print("ERROR " + e)
    if errors:
        print(f"FAILED  {len(errors)} 个错误")
        return 1
    if blocked:
        for b in blocked:
            print("BLOCKED " + b)
        print("BLOCKED  格式通过，但存在待确认（阻塞）问题，需求待确认")
        return 3
    if exit_gate:
        for d in default_adopted:
            print("DEFAULT_ADOPTED " + d)
        print("OK  需求准出门禁校验通过；业务事实以实际证据为准")
    else:
        print("OK  结构校验通过；业务事实以实际证据为准")
    return 0


if __name__ == "__main__":
    sys.exit(main())
