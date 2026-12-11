#!/usr/bin/env python3
"""校验 requirements.md 的公司需求规格说明书结构和基本格式。

用法: python3 check_requirements.py <requirements.md>
退出码: 0 通过；1 格式错误；2 文件不可读。
本脚本只校验文档结构和基本格式，不代替需求评审、G0 准入或业务正确性审查。
第 1—4 章为固定结构；第 5 章仅在存在适用的非功能性需求时出现。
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
SUBSECTIONS = {
    1: ["1.1 编写目的", "1.2 假定和约束", "1.3 术语定义", "1.4 文档编写约定", "1.5 参考资料"],
    2: ["2.1 需求背景", "2.2 需求描述", "2.3 业务流程分析", "2.4 需求目标", "2.5 功能综述"],
}
HEADER_KEYS = ["项目名称", "需求编号", "产品/系统", "版本号", "客户/需求提出方", "编制部门", "编制人员", "编制日期", "文档密级"]
PLACEHOLDERS = [(r"\{[^{}]+\}", "模板占位符"), (r"【(填写|请|待|示例)[^】]*】", "模板占位符"), (r"\bTBD\b", "TBD"), (r"待补", "待补")]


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


def has_nfr_content(body):
    """第 5 章必须有实际要求，不能只保留标题或空表头。"""
    lines = [line.strip() for line in body if line.strip()]
    prose = [
        line for line in lines
        if not line.startswith("#")
        and not line.startswith("|")
        and not re.fullmatch(r"[-*_ ]+", line)
    ]
    if prose:
        return True

    table_lines = [line for line in lines if line.startswith("|")]
    for index, line in enumerate(table_lines):
        if re.fullmatch(r"\|[\s:|\-]+\|", line):
            return any(
                row.startswith("|") and any(cell.strip() for cell in row.strip("|").split("|"))
                for row in table_lines[index + 1:]
            )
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
        errors.append("首行必须为 # 需求规格说明书：<需求标题>")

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
        errors.append(f"第 {line} 行：发现非公司模板一级章节 {n}；需求管理、验收、待确认和设计任务内容不得作为需求规格说明书独立章节")

    for n, _ in REQUIRED_SECTIONS:
        if n in sections and not "\n".join(sections[n]["body"]).strip():
            errors.append(f"章节 {n} 内容为空")

    if 5 in sections and not has_nfr_content(sections[5]["body"]):
        errors.append("第 5 章没有实际非功能性需求；没有适用的非功能要求时应删除整章，不保留空标题或“不适用”占位")

    for n, required in SUBSECTIONS.items():
        body = "\n".join(sections.get(n, {}).get("body", []))
        for heading in required:
            if not re.search(r"^## " + re.escape(heading) + r"\s*$", body, re.M):
                errors.append(f"章节 {n} 缺少小节：## {heading}")

    if 3 in sections:
        body = "\n".join(sections[3]["body"])
        if not re.search(r"^## 3\.1\s+.+$", body, re.M):
            errors.append("第 3 章至少需要一个模块/子系统（如 3.1 模块或子系统 A）")
        if not re.search(r"^### 3\.1\.1\s+.+$", body, re.M):
            errors.append("第 3 章至少需要一个具体功能（如 3.1.1 AC-001 功能名称）")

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

    print("OK  公司需求规格说明书结构和基本格式校验通过")
    print("NOTE  本校验不代表需求已评审、G0 准入或业务正确性审查通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
