#!/usr/bin/env python3
"""校验需求澄清文档的固定结构、编号和基本格式。

用法: python3 check_requirements.py <requirements.md>
退出码: 0 通过；1 格式错误；2 文件不可读。
本脚本只检查结构和格式，不代替业务分析、证据充分性判断或 G0 门禁。
文档必须保留第 1—13 章；第 6、7、8 章不适用时须明确写出“不涉及：<依据>”。
"""
import argparse
import json
import re
import sys
from pathlib import Path

REQUIRED_SECTIONS = [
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
HEADER_KEYS = ["需求编号", "需求分析任务", "目标版本", "客户", "更新时间"]
ID_PATTERNS = {
    "BR": re.compile(r"^BR-\d{3}$"),
    "FR": re.compile(r"^FR-\d{3}$"),
    "EX": re.compile(r"^EX-\d{3}$"),
    "API": re.compile(r"^API-\d{3}$"),
    "AC": re.compile(r"^AC-\d+$"),
    "Q": re.compile(r"^Q-\d+$"),
    "E": re.compile(r"^E-\d{2,}$"),
}
PLACEHOLDER_PATTERNS = [
    (re.compile(r"【[^】]*】"), "未替换的填写占位符"),
    (re.compile(r"YYYY-MM-DD"), "未替换的日期占位符"),
    (re.compile(r"<(?:名称|附件ID|一句依据|依据)>"), "未替换的尖括号占位符"),
    (re.compile(r"\{[^{}]+\}"), "未替换的花括号占位符"),
]

def parse_document(lines):
    header, sections, headings = {}, {}, []
    current = None
    in_fence = False
    for number, raw in enumerate(lines, 1):
        if raw.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        match = re.match(r"^## (\d{1,2})\.\s+(.+?)\s*$", raw)
        if match:
            current = int(match.group(1))
            headings.append((number, current, match.group(2)))
            sections.setdefault(current, {"title": match.group(2), "line": number, "body": []})
            continue
        if current is None:
            match = re.match(r"^-\s+([^：:]+)[：:]\s*(.*)$", raw)
            if match:
                header.setdefault(match.group(1).strip(), (number, match.group(2).strip()))
        elif current is not None:
            sections[current]["body"].append(raw)
    return header, sections, headings

def section_text(section):
    return "\n".join(section.get("body", []))

def section_content_present(section):
    body = section_text(section)
    retained = []
    table_headers = {
        "来源", "内容", "提炼要点", "状态（已获取/缺失）", "规则编号", "业务规则描述", "处理方式", "依据/状态",
        "序号", "场景", "前置条件", "操作步骤", "预期结果",
        "功能编号", "功能名称", "功能描述", "对应规则", "优先级", "关联规则与验收", "受阻/假设项",
        "编号", "异常场景", "异常/边界场景", "预期处理方式", "结论", "证据位置", "现状结论", "语义符号（类#方法 / 表.字段）", "物理坐标（路径:行号）", "链路职责", "证据编号", "来源性质与语义符号", "实际位置与版本", "适用范围与限制",
        "AC", "验收条件（可观测）", "验收条件（可观测、可量化）", "对应", "确定性状态",
        "问题", "影响", "状态", "默认采用值及依据",
        "类型", "理由", "理由（依据目标版本代码现状与阻塞情况）", "备选", "业务概念", "系统编码/枚举/表字段", "本需求精确口径（含排除项）", "影响范围（关联 FR/AC）"
    }
    for raw in body.splitlines():
        line = raw.strip()
        if not line or line.startswith(">"):
            continue
        if line.startswith("|"):
            if re.fullmatch(r"\|[\s:|\-]+\|", line):
                continue
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            if cells and all(cell in table_headers for cell in cells):
                continue
            cleaned = []
            for cell in cells:
                cell = re.sub(r"【[^】]*】", "", cell)
                cell = re.sub(r"<[^>]*>", "", cell)
                if cell not in {"", "—", "-"}:
                    cleaned.append(cell)
            if cleaned:
                retained.extend(cleaned)
            continue
        line = re.sub(r"【[^】]*】", "", line)
        line = re.sub(r"<[^>]*>", "", line)
        line = re.sub(r"\s+", "", line)
        if line:
            retained.append(line)
    return bool(retained)

def extract_table_ids(body, column=0):
    found = []
    for line in body.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) <= column or re.fullmatch(r"[-: ]+", cells[column]):
            continue
        found.append(cells[column])
    return found

def check_ids(errors, body, prefix, label):
    pattern = ID_PATTERNS[prefix]
    for value in extract_table_ids(body):
        if value in {prefix, "编号", "规则编号", "功能编号", "AC"}:
            continue
        if value.startswith(prefix + "-") and not pattern.fullmatch(value):
            errors.append(f"{label}编号格式错误：{value}")

def check_image_inventory(errors, warnings, text, receipt_paths):
    """Compare explicit inventory and document rows, not visual understanding."""
    records, images = {}, {}
    for path in receipt_paths:
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
            coverage = data["coverage"]
            for record in coverage["records"]:
                key = (record["source_kind"], record["source_id"])
                if record["status"] == "acquired" or key not in records:
                    records[key] = record["status"]
            for item in data["images"]:
                key = (item["source_kind"], item["source_id"], item["field"], item["position"])
                if item.get("file") or key not in images:
                    images[key] = item
        except (OSError, UnicodeError, ValueError, KeyError, TypeError):
            errors.append(f"无法读取有效图片覆盖回执：{path}")
    for (kind, number), status in sorted(records.items()):
        if status != "acquired":
            warnings.append(f"{kind}/{number} 原始详情尚未扫描，图片总数未知")
    _, sections, _ = parse_document(text.splitlines())
    rows = {}
    for raw in section_text(sections.get(2, {})).splitlines():
        if not raw.strip().startswith("|"):
            continue
        cells = [c.strip() for c in raw.strip().strip("|").split("|")]
        if len(cells) != 3:
            continue
        for marker in re.findall(r"\[图片:(?:story|task)/[^/\]\s]+/[^/\]\s]+/\d+\]", cells[0] + " " + cells[1]):
            rows.setdefault(marker, []).append(cells)
    for (kind, number, field, position), item in sorted(images.items()):
        marker = f"[图片:{kind}/{number}/{field}/{position}]"
        matches = rows.get(marker, [])
        if len(matches) != 1:
            errors.append(f"第 2 章须独立登记图片 {marker}（实际 {len(matches)} 行）")
            continue
        _, finding, status = matches[0]
        if status == "已获取":
            path = item.get("file")
            if not path or f"[原件:{path}]" not in finding:
                errors.append(f"{marker} 声明已获取但未引用回执原件")
        elif status == "缺失":
            warnings.append(f"{marker} 已登记缺失，未证明图片语义已读取")
        else:
            errors.append(f"{marker} 必须声明已获取或缺失")
    # No semantic gate: even a complete inventory cannot prove the model saw the pixels.


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("document")
    parser.add_argument("--evidence-receipt", action="append", default=[],
                        help="本轮图片覆盖回执，可重复传入补录回执")
    args = parser.parse_args()
    try:
        text = Path(args.document).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"ERROR 无法读取文件: {exc}")
        return 2

    errors = []
    lines = text.splitlines()
    if not lines or not re.match(r"^# 需求澄清：\S+", lines[0]):
        errors.append("首行必须为 # 需求澄清：<需求标题>")
    if len(re.findall(r"^# 需求澄清：", text, re.M)) != 1:
        errors.append("文档只能有一个需求标题，标题不得附加任务编号")

    header, sections, headings = parse_document(lines)
    for key in HEADER_KEYS:
        if key not in header:
            errors.append(f"文档头部缺少字段：{key}")
        elif not header[key][1]:
            errors.append(f"文档头部字段为空：{key}")
    if "目标版本" in header and not header["目标版本"][1]:
        errors.append("目标版本为必填项")
    if "需求分析任务" in header and re.search(r"任务类型|状态|需求分析", header["需求分析任务"][1]):
        errors.append("需求分析任务字段只能填写任务编号，不得填写类型或状态")
    if "客户" in header and header["客户"][1] in {"通用需求", "未知", "待确认"}:
        errors.append("客户字段只填写客户名称；通用需求填写“通用”")
    if "更新时间" in header and header["更新时间"][1] and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", header["更新时间"][1]):
        errors.append("更新时间必须使用 YYYY-MM-DD 格式")

    # 执行摘要与就绪门控
    summary_keys = ["一句话目标", "变更硬边界", "置信度概览", "下游准入许可", "关键阻塞索引"]
    if "**执行摘要与就绪门控**" not in text:
        errors.append("缺少「执行摘要与就绪门控」")
    for key in summary_keys:
        if not re.search(rf"^- \*\*{re.escape(key)}\*\*：[\s]*\S", text, re.M):
            errors.append(f"执行摘要缺少或未填写：{key}")
    if not re.search(r"^- \*\*置信度概览\*\*：阻塞\s+\d+\s*项\s*/\s*假设\s+\d+\s*项\s*/\s*推断\s+\d+\s*项\s*$", text, re.M):
        errors.append("置信度概览必须按“阻塞 X 项 / 假设 Y 项 / 推断 Z 项”填写整数")
    gate = re.search(r"^- \*\*下游准入许可\*\*：(.*)$", text, re.M)
    if gate and gate.group(1).strip() not in ("可直接进入 102/103/106 设计", "仅可出框架草案，阻塞项闭环前禁止定稿编码"):
        errors.append("下游准入许可必须明确选择两种准入状态之一")

    expected = {n for n, _ in REQUIRED_SECTIONS}
    actual = [n for _, n, _ in headings]
    if actual != list(range(1, 14)):
        errors.append("一级章节必须按 1—13 顺序各出现一次，不得缺失、重复或调整顺序")
    for n, title in REQUIRED_SECTIONS:
        if n not in sections:
            errors.append(f"缺少章节：## {n}. {title}")
        elif sections[n]["title"] != title:
            sec = sections[n]
            errors.append(f"第 {sec['line']} 行：章节 {n} 标题必须为「{title}」")
    for n in sorted(set(actual) - expected):
        errors.append(f"发现未定义的一级章节：{n}")

    for n in (6, 7, 8):
        if n in sections:
            body = section_text(sections[n])
            start = sections[n]["line"]
            end = next((line - 1 for line, number, _ in headings if number > n), len(lines))
            meaningful = [line.strip() for line in lines[start:end] if line.strip()]
            declarations = [re.match(r"^(?:[-*]\s+)?(?:\*\*)?不涉及[:：]\s*(.*)$", line)
                            for line in meaningful]
            declarations = [match for match in declarations if match]
            if declarations:
                if len(meaningful) != 1:
                    errors.append(f"第 {n} 章声明“不涉及”时只能保留一行依据，不得同时填写实际需求")
                if not declarations[0].group(1).strip(" *"):
                    errors.append(f"第 {n} 章写“不涉及”时必须在冒号后说明依据")
            elif any(line.strip("* ") == "不涉及" for line in meaningful):
                errors.append(f"第 {n} 章写“不涉及”时必须在冒号后说明依据")
            elif not section_content_present(sections[n]):
                errors.append(f"第 {n} 章必须填写实际内容，或写明“不涉及：<一句依据>”")

    for n, sec in sections.items():
        if not section_content_present(sec):
            errors.append(f"第 {n} 章内容为空")

    # 所有 Markdown 表格最多五列；复杂规则与计算应移出表格。
    in_fence = False
    for number, raw in enumerate(lines, 1):
        if raw.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence or not raw.strip().startswith("|"):
            continue
        cells = [cell.strip() for cell in raw.strip().strip("|").split("|")]
        if len(cells) > 5:
            errors.append(f"第 {number} 行表格有 {len(cells)} 列，最多允许 5 列")

    # 编号格式和重复性检查
    for n, prefix, label in [(4, "BR", "业务规则"), (5, "FR", "功能"), (9, "EX", "异常"), (11, "AC", "验收"), (12, "Q", "待确认")]:
        if n in sections:
            ids = []
            for value in extract_table_ids(section_text(sections[n])):
                if value.startswith(prefix + "-"):
                    if not ID_PATTERNS[prefix].fullmatch(value):
                        errors.append(f"{label}编号格式错误：{value}")
                    ids.append(value)
            duplicates = sorted({x for x in ids if ids.count(x) > 1})
            if duplicates:
                errors.append(f"{label}编号重复：" + "、".join(duplicates))
    if 7 in sections:
        ids = []
        for line in section_text(sections[7]).splitlines():
            if line.strip().startswith("|"):
                cells = [c.strip() for c in line.strip("|").split("|")]
                if cells and cells[0].startswith("API-"):
                    ids.append(cells[0])
                    if not ID_PATTERNS["API"].fullmatch(cells[0]):
                        errors.append(f"接口编号格式错误：{cells[0]}")
        if len(ids) != len(set(ids)):
            errors.append("接口编号重复")

    # Existing source and baseline slots: check declarations, not source truth.
    task_rows = []
    for raw in section_text(sections.get(2, {})).splitlines():
        if not raw.strip().startswith("|"):
            continue
        cells = [c.strip() for c in raw.strip().strip("|").split("|")]
        if len(cells) != 3:
            continue
        source, finding, status = cells
        if source.startswith("当前任务描述"):
            task_rows.append((finding, status))
        original = re.search(r"附图|图片|截图|附件", source)
        empty = source == "附件" and re.search(r"无附件|files\s*为空", finding)
        if original and not empty and status.startswith("已获取"):
            if not re.search(r"\[原件:[^\]\s][^\]]*\]", finding):
                errors.append(f"第 2 章 {source} 声明已获取但缺少原件位置 [原件:...]")
    task_id = header.get("需求分析任务", (0, ""))[1]
    if task_id and task_id not in {"无", "不适用"}:
        if len(task_rows) != 1 or not task_rows[0][0] or task_rows[0][1] not in {"已获取", "缺失"}:
            errors.append("第 2 章须独立登记当前任务描述及实际获取状态")

    # Resolve evidence IDs in the existing chapter 10 table; no claim of authenticity.
    evidence_ids = set()
    for raw in section_text(sections.get(10, {})).splitlines():
        if not raw.strip().startswith("|"):
            continue
        cells = [c.strip() for c in raw.strip().strip("|").split("|")]
        if not cells or not cells[0].startswith("E-"):
            continue
        eid = cells[0]
        if not ID_PATTERNS["E"].fullmatch(eid) or len(cells) != 5 or not all(cells):
            errors.append(f"第 10 章证据编号或登记字段不完整：{eid}")
            continue
        if eid in evidence_ids:
            errors.append(f"第 10 章证据编号重复：{eid}")
        evidence_ids.add(eid)
    for line_no, raw in enumerate(lines, 1):
        for eid in re.findall(r"\[(E-\d+)\]", raw):
            if eid not in evidence_ids:
                errors.append(f"第 {line_no} 行引用未登记证据 {eid}；在第 10 章登记实际来源，不替换证据性质")

    for raw in section_text(sections.get(10, {})).splitlines():
        if re.match(r"^-\s+\*\*代码依据基线\*\*：", raw):
            verified = "目标版本已核验" in raw
            unverified = "目标版本未核验" in raw
            if verified == unverified:
                errors.append("第 10 章代码依据基线必须明确且唯一声明目标版本已核验或目标版本未核验")

    if 12 in sections:
        body = section_text(sections[12])
        allowed = {"待确认（阻塞）", "已确认", "默认采用"}
        expected_header = ["编号", "问题", "影响范围（关联 FR/AC）", "状态", "默认采用值及依据"]
        rows = [[c.strip() for c in line.strip().strip("|").split("|")]
                for line in body.splitlines() if line.strip().startswith("|")]
        blocked_ids = set()
        assumed_ids = set()
        if rows and rows[0] != expected_header:
            errors.append("第 12 章表头及列顺序必须与模板一致")
        for cells in rows:
            if cells and cells[0].startswith("Q-"):
                if len(cells) != 5:
                    errors.append(f"待确认事项必须为 5 列：{cells[0]}")
                    continue
                if cells[3] not in allowed:
                    errors.append(f"待确认事项状态非法：{cells[3]}")
                if cells[3] == "待确认（阻塞）":
                    blocked_ids.add(cells[0])
                elif cells[3] == "默认采用":
                    assumed_ids.add(cells[0])
                if cells[3] in {"已确认", "默认采用"} and cells[4] in {"", "-", "—", "无"}:
                    errors.append(f"{cells[0]} {cells[3]} 缺少裁决依据")
        # Check only explicit declared dependencies, not inferred business semantics.
        def id_rows(section_number, prefix, width):
            result = {}
            for raw in section_text(sections.get(section_number, {})).splitlines():
                if not raw.strip().startswith("|"):
                    continue
                cells = [c.strip() for c in raw.strip().strip("|").split("|")]
                if len(cells) == width and ID_PATTERNS[prefix].fullmatch(cells[0]):
                    result[cells[0]] = cells
            return result

        functions = id_rows(5, "FR", 5)
        acceptances = id_rows(11, "AC", 4)
        questions = id_rows(12, "Q", 5)
        # Index explicit reverse dependencies once; do not infer business relationships.
        q_pattern = re.compile(r"(?<![A-Za-z0-9])Q-\d+(?!\d)")
        fr_pattern = re.compile(r"(?<![A-Za-z0-9])FR-\d{3}(?!\d)")
        ac_pattern = re.compile(r"(?<![A-Za-z0-9])AC-\d+(?!\d)")
        status_tags = re.compile(r"\[(假设|阻塞)[:：](Q-\d+)(?:[（(][^)\]）]*[）)])?\]")
        reverse_fr, reverse_ac = {}, {}
        for fid, cells in functions.items():
            for qid in set(q_pattern.findall(cells[4])):
                reverse_fr.setdefault(qid, set()).add(fid)
        for aid, cells in acceptances.items():
            for kind, qid in set(status_tags.findall(cells[3])):
                if (kind == "阻塞" and qid in blocked_ids) or (kind == "假设" and qid in assumed_ids):
                    reverse_ac.setdefault(qid, set()).add(aid)
        for qid in sorted((blocked_ids | assumed_ids) & questions.keys()):
            cells = questions[qid]
            kind = "阻塞" if qid in blocked_ids else "假设"
            declared_fr = set(fr_pattern.findall(cells[2]))
            declared_ac = set(ac_pattern.findall(cells[2]))
            actual_fr = reverse_fr.get(qid, set())
            actual_ac = reverse_ac.get(qid, set())
            for fid in sorted(declared_fr - actual_fr):
                if fid not in functions:
                    errors.append(f"{qid} 引用不存在的功能 {fid}")
                else:
                    errors.append(f"{qid} {kind}未传播到 {fid} 的受阻/假设项")
            for aid in sorted(declared_ac - actual_ac):
                if aid not in acceptances:
                    errors.append(f"{qid} 引用不存在的验收 {aid}")
                else:
                    errors.append(f"{qid} {kind}未传播到 {aid} 的确定性状态")
            for fid in sorted(actual_fr - declared_fr):
                errors.append(f"{fid} 依赖 {qid} 但第 12 章未登记该功能")
            for aid in sorted(actual_ac - declared_ac):
                errors.append(f"{aid} 依赖 {qid} 但第 12 章未登记该验收")
        # Scan explicit status tags throughout the document, including formula blocks.
        for number, raw in enumerate(lines, 1):
            row_id = re.match(r"^\s*\|\s*(AC-\d+)\s*\|", raw)
            label = row_id.group(1) if row_id else f"第 {number} 行"
            for kind, qid in set(status_tags.findall(raw)):
                if kind == "阻塞" and qid not in blocked_ids:
                    errors.append(f"{label} 引用未登记为阻塞的 {qid}")
                elif kind == "假设" and qid in blocked_ids:
                    errors.append(f"{label} 不得将阻塞项 {qid} 标为假设")
                elif kind == "假设" and qid not in assumed_ids:
                    errors.append(f"{label} 引用未登记为默认采用的 {qid}")
        for fid, cells in functions.items():
            for qid in set(re.findall(r"(?<![A-Za-z0-9])Q-\d+(?!\d)", cells[4])):
                if qid not in blocked_ids | assumed_ids:
                    errors.append(f"{fid} 受阻/假设项引用无效状态的 {qid}")
        for aid, cells in acceptances.items():
            # An explicitly referenced unresolved Q must be reflected in the status cell.
            tags = set(status_tags.findall(cells[3]))
            if tags and "已确定" in status_tags.sub("", cells[3]):
                errors.append(f"{aid} 确定性状态不得同时声明已确定和未决依赖")
            if not tags and cells[3].strip() != "已确定":
                errors.append(f"{aid} 确定性状态缺少明确标记")
            for qid in set(re.findall(r"(?<![A-Za-z0-9])Q-\d+(?!\d)", " ".join(cells[1:]))):
                if qid in blocked_ids and ("阻塞", qid) not in tags:
                    errors.append(f"{aid} 显式依赖阻塞 {qid}，确定性状态未标注")
                elif qid in assumed_ids and ("假设", qid) not in tags:
                    errors.append(f"{aid} 显式依赖假设 {qid}，确定性状态未标注")
        summary = re.search(r"^- \*\*置信度概览\*\*：阻塞\s+(\d+)\s*项", text, re.M)
        if summary and int(summary.group(1)) != len(blocked_ids):
            errors.append("执行摘要阻塞数量与第 12 章阻塞事项不一致")
        assumption_summary = re.search(r"^- \*\*置信度概览\*\*：阻塞\s+\d+\s*项\s*/\s*假设\s+(\d+)\s*项", text, re.M)
        if assumption_summary and int(assumption_summary.group(1)) != len(assumed_ids):
            errors.append("执行摘要假设数量与第 12 章默认采用事项不一致")
        inference_summary = re.search(r"^- \*\*置信度概览\*\*：阻塞\s+\d+\s*项\s*/\s*假设\s+\d+\s*项\s*/\s*推断\s+(\d+)\s*项\s*$", text, re.M)
        body_start = headings[0][0] - 1 if headings else len(lines)
        inference_count = sum(line.count("[推断]") for line in lines[body_start:])
        if inference_summary and int(inference_summary.group(1)) != inference_count:
            errors.append("执行摘要推断数量与正文标记不一致")
        if blocked_ids and gate and "可直接进入 102/103/106 设计" in gate.group(1):
            errors.append("存在阻塞事项时不得声明可直接进入设计")
        index = re.search(r"^- \*\*关键阻塞索引\*\*：(.*)$", text, re.M)
        if index and set(re.findall(r"Q-\d+", index.group(1))) != blocked_ids:
            errors.append("关键阻塞索引与第 12 章阻塞事项不一致")
        if not rows and body.strip() != "无":
            errors.append("第 12 章无待确认事项时必须整章写“无”")

    if 13 in sections:
        selected_rows = []
        for line in section_text(sections[13]).splitlines():
            if not line.strip().startswith("|"):
                continue
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            if cells and cells[0] in {"102 概要设计", "103 详细设计", "106 架构设计"}:
                selected_rows.append(cells[0])
        if len(selected_rows) != 1:
            errors.append("第 13 章必须且只能选择一种设计类型：102/103/106")

    # 代码基线和实现锚点只能放在第 10 章。
    outside_evidence = "\n".join(section_text(sec) for number, sec in sections.items() if number != 10)
    if re.search(r"代码依据基线|代码快照基线|仓库\s*/\s*分支\s*/\s*commit", outside_evidence):
        errors.append("代码依据基线只能填写在第 10 章")
    implementation_pattern = re.compile(r"(?:\.java:\d+|\.ts:\d+|\.js:\d+|\.py:\d+|#[A-Za-z_$][\w$]*\s*\(|\b[A-Z][A-Za-z0-9_$]*(?:Service|Controller|Mapper|Repository|Manager)\b)")
    for number in list(range(1, 10)) + [11, 12, 13]:
        if number not in sections:
            continue
        body = section_text(sections[number])
        if implementation_pattern.search(body) or re.search(r"\[码[:：]", body):
            errors.append(f"第 {number} 章出现实现现状锚点；实际代码证据迁入第 10 章并引用 [E-01] 等真实编号，不得改成设计或业务出处")

    if "<!--" in text or "-->" in text:
        errors.append("定稿文档必须删除模板填充规则注释块")
    if re.search(r"^>\s*填充说明", text, re.M):
        errors.append("定稿文档必须删除所有“> 填充说明”行")

    for number, line in enumerate(lines, 1):
        if "\ufffd" in line:
            errors.append(f"第 {number} 行含乱码字符")
        for pattern, label in PLACEHOLDER_PATTERNS:
            if pattern.search(line):
                errors.append(f"第 {number} 行：{label}")
                break
        if "已核实" in line:
            errors.append(f"第 {number} 行不应出现“已核实”标签，应直接提供证据")

    warnings = []
    if args.evidence_receipt:
        check_image_inventory(errors, warnings, text, args.evidence_receipt)
    for warning in warnings:
        print("WARN " + warning)
    if errors:
        for error in errors:
            print("ERROR " + error)
        print(f"FAILED  {len(errors)} 个错误")
        return 1
    print("OK  需求澄清文档结构、编号和基本格式校验通过")
    print("NOTE  本校验仅检查文档声明与结构一致性，不证明原件已阅读、目标版本真实或默认采用语义合理")
    return 0

if __name__ == "__main__":
    sys.exit(main())
