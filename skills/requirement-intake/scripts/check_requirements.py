#!/usr/bin/env python3
"""校验 requirements.md 的基本结构和格式。

用法: python3 check_requirements.py <requirements.md>
退出码: 0 通过；1 格式错误；2 文件不可读。
本脚本只检查结构和格式，不代替业务分析、需求评审或 G0 准入。
第 1—4 章为固定章节；第 5 章仅在存在实际非功能性要求时出现。
"""
import re
import sys
from pathlib import Path

REQUIRED_SECTIONS = [
    (1, "引言"),
    (2, "需求综述"),
    (3, "功能需求"),
    (4, "接口需求"),
]
OPTIONAL_SECTIONS = {5: "非功能性需求"}
REQUIRED_SUBSECTIONS = {
    1: ["1.2 资料依据"],
    2: ["2.1 需求背景", "2.2 需求描述", "2.4 业务范围与系统边界"],
}
HEADER_KEYS = [
    "项目名称",
    "需求编号",
    "产品/系统",
    "客户/需求提出方",
    "目标版本",
    "编制人",
    "编制日期",
    "文档版本",
]
PLACEHOLDERS = [
    (r"\{[^{}]+\}", "模板占位符"),
    (r"【(填写|请|待|示例)[^】]*】", "模板占位符"),
    (r"\bTBD\b", "TBD"),
    (r"待补", "待补"),
]


def parse_document(lines):
    header, sections, headings = {}, {}, []
    current, in_fence = None, False
    for number, raw in enumerate(lines, 1):
        if raw.strip().startswith(chr(96) * 3):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        match = re.match(r"^# ([1-9])\s+(.+?)\s*$", raw)
        if match:
            current = int(match.group(1))
            headings.append((number, current, match.group(2)))
            sections.setdefault(current, {"title": match.group(2), "line": number, "body": []})
            continue
        if current is None:
            match = re.match(r"^\*\*(.+?)：\*\*\s*(.*)$", raw)
            if match:
                header.setdefault(match.group(1).strip(), (number, match.group(2).strip()))
        else:
            sections[current]["body"].append(raw)
    return header, sections, headings


def has_actual_content(body):
    """排除标题、表格表头/分隔行、纯占位符和模板说明后的实际内容。"""
    lines = [line.strip() for line in body]
    for index, line in enumerate(lines):
        if not line or line.startswith("#"):
            continue
        if re.fullmatch(r"[-*_ ]+", line):
            continue
        if line.startswith("|"):
            # Markdown 表头后紧跟分隔行；表头本身不算实际需求内容。
            if index + 1 < len(lines) and re.fullmatch(r"\|[\s:|\-]+\|", lines[index + 1]):
                continue
            if re.fullmatch(r"\|[\s:|\-]+\|", line):
                continue
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            meaningful = [
                cell for cell in cells
                if cell and not re.fullmatch(r"\{[^{}]+\}", cell)
                and not re.fullmatch(r"[-*_ ]+", cell)
            ]
            if meaningful:
                return True
            continue
        cleaned = re.sub(r"\*\*[^*]+：\*\*", "", line)
        cleaned = re.sub(r"\{[^{}]+\}", "", cleaned)
        cleaned = re.sub(r"\[[^\]]+\]", "", cleaned)
        cleaned = re.sub(r"[：:；;，,。.!！?？\s]", "", cleaned)
        if cleaned:
            return True
    return False


def has_table_data(body):
    """判断表格是否至少包含一行真实数据，而非只有表头或占位符。"""
    lines = [line.strip() for line in body]
    for index, line in enumerate(lines):
        if not line.startswith("|"):
            continue
        if re.fullmatch(r"\|[\s:|\-]+\|", line):
            continue
        if index + 1 < len(lines) and re.fullmatch(r"\|[\s:|\-]+\|", lines[index + 1]):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if any(cell and not re.fullmatch(r"\{[^{}]+\}", cell) for cell in cells):
            return True
    return False


def has_nfr_content(body):
    """第 5 章必须有实际要求；模板说明、表头和占位符不算需求。"""
    lines = [line.strip() for line in body]
    for index, line in enumerate(lines):
        if not line or line.startswith("#"):
            continue
        if line.startswith("|"):
            if index + 1 < len(lines) and re.fullmatch(r"\|[\s:|\-]+\|", lines[index + 1]):
                continue
            if re.fullmatch(r"\|[\s:|\-]+\|", line):
                continue
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            if any(
                cell and not re.fullmatch(r"\{[^{}]+\}", cell)
                for cell in cells
            ):
                return True
            continue
        if line.startswith("只记录本次需求明确提出或有权威依据支持的非功能性要求"):
            continue
        cleaned = re.sub(r"\{[^{}]+\}", "", line)
        cleaned = re.sub(r"\[[^\]]+\]", "", cleaned)
        cleaned = re.sub(r"[：:；;，,。.!！?？\s]", "", cleaned)
        if cleaned:
            return True
    return False


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    try:
        text = Path(sys.argv[1]).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"ERROR 无法读取文件: {exc}")
        return 2

    errors = []
    lines = text.splitlines()
    if not lines or not re.match(r"^# 需求规格说明书：\S+", lines[0]):
        errors.append("首行必须为 # 需求规格说明书：<需求名称>")

    header, sections, headings = parse_document(lines)
    for key in HEADER_KEYS:
        if key not in header:
            errors.append(f"文档基本信息缺少字段：{key}")
        elif not header[key][1]:
            errors.append(f"文档基本信息字段为空：{key}")

    expected = {n for n, _ in REQUIRED_SECTIONS} | set(OPTIONAL_SECTIONS)
    for n, title in REQUIRED_SECTIONS:
        if n not in sections:
            errors.append(f"缺少章节：# {n} {title}")
        elif sections[n]["title"] != title:
            section = sections[n]
            errors.append(f"第 {section['line']} 行：章节 {n} 标题应为「{title}」，当前为「{section['title']}」")

    for n, title in OPTIONAL_SECTIONS.items():
        if n in sections and sections[n]["title"] != title:
            section = sections[n]
            errors.append(f"第 {section['line']} 行：章节 {n} 标题应为「{title}」，当前为「{section['title']}」")

    actual = [n for _, n, _ in headings]
    if actual != sorted(actual):
        errors.append("一级章节顺序错误")
    for n in sorted(set(actual) - expected):
        line = next(row[0] for row in headings if row[1] == n)
        errors.append(f"第 {line} 行：发现未定义的一级章节 {n}")

    for n, _ in REQUIRED_SECTIONS:
        if n in sections and not has_actual_content(sections[n]["body"]):
            errors.append(f"章节 {n} 内容为空")

    if 5 in sections and not has_nfr_content(sections[5]["body"]):
        errors.append("第 5 章没有实际非功能性要求；没有适用要求时应删除整章")

    for n, required in REQUIRED_SUBSECTIONS.items():
        body = "\n".join(sections.get(n, {}).get("body", []))
        for heading in required:
            if not re.search(r"^## " + re.escape(heading) + r"\s*$", body, re.M):
                errors.append(f"章节 {n} 缺少小节：## {heading}")

    if 1 in sections:
        body = sections[1]["body"]
        evidence_start = next(
            (i for i, line in enumerate(body) if line.strip() == "## 1.2 资料依据"),
            None,
        )
        if evidence_start is not None:
            evidence_end = next(
                (i for i in range(evidence_start + 1, len(body)) if body[i].strip().startswith("## ")),
                len(body),
            )
            if not has_table_data(body[evidence_start + 1:evidence_end]):
                errors.append("1.2 资料依据至少需要登记一项实际读取并用于分析的来源")

    if 3 in sections:
        body = "\n".join(sections[3]["body"])
        if not re.search(r"^## 3\.\d+\s+.+$", body, re.M):
            errors.append("第 3 章至少需要一个实际业务模块")
        feature_titles = re.findall(r"^### 3\.\d+\.\d+\s+(.+)$", body, re.M)
        if not feature_titles:
            errors.append("第 3 章至少需要一个具体功能")
        else:
            feature_ids = []
            for title in feature_titles:
                match = re.match(r"^(AC-[A-Za-z0-9-]+)\s+.+$", title)
                if not match:
                    errors.append(f"功能标题缺少 AC 编号或名称：{title}")
                else:
                    feature_ids.append(match.group(1))
            duplicates = sorted({item for item in feature_ids if feature_ids.count(item) > 1})
            if duplicates:
                errors.append("功能 AC 编号重复：" + "、".join(duplicates))

    for number, line in enumerate(lines, 1):
        if "\ufffd" in line:
            errors.append(f"第 {number} 行含乱码字符（编码损坏）")
        for pattern, label in PLACEHOLDERS:
            if re.search(pattern, line):
                errors.append(f"第 {number} 行：含未替换的{label}")
                break

    if errors:
        for error in errors:
            print("ERROR " + error)
        print(f"FAILED  {len(errors)} 个错误")
        return 1

    print("OK  需求文档基本结构和格式校验通过")
    print("NOTE  本校验不代表业务分析、需求评审或 G0 准入通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
