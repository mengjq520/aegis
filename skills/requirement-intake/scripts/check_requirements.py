#!/usr/bin/env python3
"""校验 requirements.md 是否符合公司《需求规格说明书》章节结构。

用法: python3 check_requirements.py <requirements.md>
退出码: 0 通过；1 格式错误；2 文件不可读。
本脚本只校验需求规格说明书本身，不承担审批、验收、待确认问题或设计任务门禁。
"""
import re
import sys
from pathlib import Path

SECTIONS = [(1, "引言"), (2, "需求综述"), (3, "功能需求"), (4, "接口需求"), (5, "非功能性需求")]
SUBSECTIONS = {
    1: ["1.1 编写目的", "1.2 假定和约束", "1.3 术语定义", "1.4 文档编写约定", "1.5 参考资料"],
    2: ["2.1 需求背景", "2.2 需求描述", "2.3 业务流程分析", "2.4 需求目标", "2.5 功能综述"],
    5: ["5.1 运行环境需求", "5.2 性能需求", "5.3 扩展性需求", "5.4 可靠性需求", "5.5 通用界面需求", "5.6 故障处理需求", "5.7 安全性需求", "5.8 其他需求"],
}
HEADER_KEYS = ["项目名称", "需求编号", "产品/系统", "版本号", "客户/需求提出方", "编制部门", "编制人员", "编制日期", "文档密级"]
PLACEHOLDERS = [(r"\{[^{}]+\}", "模板占位符"), (r"【(填写|请|待|示例)[^】]*】", "模板占位符"), (r"\bTBD\b", "TBD"), (r"待补", "待补")]

def parse_document(lines):
    header, sections, headings = {}, {}, []
    current, in_fence = None, False
    for number, raw in enumerate(lines, 1):
        if raw.strip().startswith("```"):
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
    expected = {n for n, _ in SECTIONS}
    for n, title in SECTIONS:
        if n not in sections:
            errors.append(f"缺少章节：# {n} {title}")
        elif sections[n]["title"] != title:
            section = sections[n]
            errors.append(f"第 {section['line']} 行：章节 {n} 标题应为「{title}」，当前为「{section['title']}」")
    actual = [n for _, n, _ in headings]
    if actual != sorted(actual):
        errors.append("一级章节顺序错误")
    for n in sorted(set(actual) - expected):
        line = next(row[0] for row in headings if row[1] == n)
        errors.append(f"第 {line} 行：发现非公司模板一级章节 {n}；需求管理、验收、待确认和设计任务内容不得作为需求规格说明书独立章节")
    for n, _ in SECTIONS:
        if n in sections and not "\n".join(sections[n]["body"]).strip():
            errors.append(f"章节 {n} 内容为空")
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
            errors.append("第 3 章至少需要一个具体功能（如 3.1.1 功能名称）")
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
    print("OK  公司需求规格说明书结构校验通过")
    print("NOTE  本校验不代表需求已评审、验收或满足后续设计准入条件")
    return 0

if __name__ == "__main__":
    sys.exit(main())
