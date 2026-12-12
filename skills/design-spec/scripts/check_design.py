#!/usr/bin/env python3
"""校验 technical-design.md 是否符合统一设计方案模板。

用法: python3 check_design.py <technical-design.md> [--type 102|103|106]
设计类型从文档头部读取；--type 用于与 Dev Hub 任务类型交叉校验。
退出码：0 通过；1 格式错误；2 文件或设计类型无效；3 上游待确认项仍阻塞。
"""
import re
import sys
from datetime import date
from pathlib import Path

REFS = Path(__file__).resolve().parent.parent / "references"
TEMPLATE = REFS / "design-solution-template.md"
TYPE_LABELS = {"102": "102 概要设计", "103": "103 详细设计", "106": "106 架构设计"}
HEADER = ["需求编号", "设计任务", "设计类型", "目标版本", "代码基线", "客户", "上游依据", "更新时间"]
CHAPTERS = [
    "1. 设计目标与需求映射", "2. 方案综述与关键决策", "3. 模块与代码变更设计",
    "4. 核心算法与口径实现", "5. 数据与配置设计", "6. 接口与契约设计",
    "7. 异常、边界与兼容性设计", "8. 非功能与性能评估",
    "9. 验证与回归方案", "10. 上线依赖、风险与回滚方案", "11. 现状代码依据",
]
SUBSECTIONS = {
    CHAPTERS[0]: ["1.1 需求承接映射", "1.2 上游待确认项落定口径"],
    CHAPTERS[1]: ["2.1 整体思路与核心流程", "2.2 关键设计决策与取舍"],
    CHAPTERS[2]: ["3.1 变更清单", "3.2 详细实现逻辑"],
    CHAPTERS[6]: ["7.1 异常与边界处理", "7.2 兼容性与个性化隔离"],
    CHAPTERS[9]: ["10.1 上下游依赖与发布顺序", "10.2 风险与回滚方案"],
}
NA_CHAPTERS = {CHAPTERS[3], CHAPTERS[4], CHAPTERS[5], CHAPTERS[7]}
TABLE_HEADERS = [
    ("版本", "修订人", "修订说明", "批准人", "发布日期"),
    ("需求/规则编号", "需求摘要", "本方案实现方式（代码/配置/脚本）", "对应变更项", "对应验收"),
    ("上游编号", "问题摘要", "当前状态（已确认/默认采用/仍阻塞）", "设计采用口径及依据"),
    ("决策编号", "决策主题", "采用方案", "备选方案及放弃理由", "影响范围"),
    ("变更编号", "仓库/模块", "文件路径（新增/修改）", "类/方法或配置项", "变更摘要"),
    ("异常编号", "异常/边界场景", "处理策略", "日志/告警与可观测点"),
    ("用例编号", "对应 AC", "验证类型（单测/集成/回归）", "测试数据与前置条件", "预期结果（可量化）"),
    ("风险编号", "风险描述", "缓解/降级措施", "回滚步骤"),
    ("结论", "证据"),
]
ID_PATTERNS = {
    "ADR": re.compile(r"^ADR-\d{3}$"), "CHG": re.compile(r"^CHG-\d{3}$"),
    "EX": re.compile(r"^EX-\d{3}$"), "TC": re.compile(r"^TC-\d{3}$"),
    "RISK": re.compile(r"^RISK-\d{3}$"),
}
PLACEHOLDERS = [
    (r"【[^】]*】", "未替换的填写占位符"),
    (r"\{设计标题\}|\{变更项标题\}", "未替换的标题占位符"),
    (r"YYYY-MM-DD", "未替换的日期占位符"),
    (r"^> 填充说明", "未删除的填充说明"),
    (r"<!--|-->", "定稿文档不得保留模板注释块"),
    (r"\bTBD\b|待补", "未完成的占位内容"),
]
FORBIDDEN = [
    (r"^锚点\s", "锚点行不得写入设计文档"),
    (r"\[已核实[^\]]*\]", "不写“已核实”标签，直接给出证据"),
    (r"流程运行|real_workload|download_attachment|OAuth|task-handoff|recovery_manifest|复跑", "运行记录不得写入设计文档"),
    (r"^# 模板版本信息\s*$", "模板管理元信息不属于设计交付内容"),
    (r"^（使用 Markdown 编辑器或文档工具自动生成目录）\s*$", "目录生成提示不属于设计交付内容"),
]


def split_row(line):
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def is_separator(line):
    return re.fullmatch(r"\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?", line.strip()) is not None


class Document:
    def __init__(self, text):
        self.lines = text.splitlines()
        self.headings = []
        self.fenced = set()
        fence = False
        for number, raw in enumerate(self.lines, 1):
            if raw.strip().startswith(chr(96) * 3):
                fence = not fence
                self.fenced.add(number)
            elif fence:
                self.fenced.add(number)
            else:
                match = re.match(r"^(#{1,6})\s+(.+?)\s*$", raw)
                if match:
                    self.headings.append((len(match.group(1)), match.group(2), number))

    def body(self, index):
        level, _, line = self.headings[index]
        end = len(self.lines) + 1
        for next_level, _, next_line in self.headings[index + 1:]:
            if next_level <= level:
                end = next_line
                break
        return [(n, self.lines[n - 1]) for n in range(line + 1, end)]

    def children(self, index):
        level = self.headings[index][0]
        result = []
        for i in range(index + 1, len(self.headings)):
            child_level = self.headings[i][0]
            if child_level <= level:
                break
            if child_level == level + 1:
                result.append(i)
        return result

    def tables(self, rows=None):
        rows = rows if rows is not None else list(enumerate(self.lines, 1))
        result, current = [], []
        for number, raw in rows + [(0, "")]:
            if number in self.fenced:
                continue
            if raw.strip().startswith("|"):
                current.append((number, raw))
            elif current:
                header = tuple(split_row(current[0][1]))
                data = [split_row(line) for _, line in current[1:] if not is_separator(line)]
                result.append((header, data, current[0][0]))
                current = []
        return result


def find_heading(doc, level, title):
    for index, (heading_level, heading, _) in enumerate(doc.headings):
        if heading_level == level and heading == title:
            return index
    return None


def section_is_na(rows):
    for _, raw in rows:
        value = raw.strip()
        if value and not value.startswith(">"):
            return value.startswith("不涉及")
    return False


def section_na_reason(rows):
    for _, raw in rows:
        value = raw.strip()
        if value and not value.startswith(">"):
            return value[len("不涉及："):].strip() if value.startswith("不涉及：") else ""
    return ""


def has_content(rows):
    return any(raw.strip() and not raw.strip().startswith(">") and not is_separator(raw.strip())
               for _, raw in rows)


def matching_tables(tables, header):
    return [table for table in tables if table[0] == tuple(header)]


def check_ids(errors, tables, header, prefix, label):
    pattern = ID_PATTERNS[prefix]
    seen = set()
    for _, rows, line in matching_tables(tables, header):
        for row in rows:
            value = row[0] if row else ""
            if value in {"", "无", "—", "-"} or not value.startswith(prefix + "-"):
                continue
            if not pattern.fullmatch(value):
                errors.append(f"第 {line} 行：{label}编号格式错误「{value}」")
            elif value in seen:
                errors.append(f"{label}编号重复：{value}")
            seen.add(value)


def main():
    args = sys.argv[1:]
    type_arg = None
    if "--type" in args:
        index = args.index("--type")
        if index + 1 >= len(args):
            print("--type 后必须提供 102、103 或 106")
            return 2
        type_arg = args[index + 1]
        del args[index:index + 2]
    if len(args) != 1:
        print(__doc__)
        return 2
    if type_arg and type_arg not in TYPE_LABELS:
        print(f"不支持的设计类型：{type_arg}")
        return 2
    try:
        text = Path(args[0]).read_text(encoding="utf-8")
        template_text = TEMPLATE.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"文件不可读：{exc}")
        return 2

    doc, template = Document(text), Document(template_text)
    if not doc.headings or doc.headings[0][0] != 1:
        print("文档首个标题必须为 H1：# 设计方案：<设计标题>")
        return 2
    title = doc.headings[0][1]
    if not title.startswith("设计方案：") or not title[len("设计方案："):].strip():
        print("文档标题必须为「设计方案：<设计标题>」")
        return 2

    errors = []
    record_index = find_heading(doc, 1, "文档修改记录")
    header_end = doc.headings[record_index][2] - 1 if record_index is not None else len(doc.lines)
    header_values = {}
    for number, raw in enumerate(doc.lines[:header_end], 1):
        match = re.match(r"^- ([^：:]+)[：:](.*)$", raw)
        if match:
            key, value = match.group(1).strip(), match.group(2).strip()
            if key in HEADER:
                header_values.setdefault(key, []).append((value, number))
    for key in HEADER:
        values = header_values.get(key, [])
        if not values:
            errors.append(f"文档头部缺少字段「{key}」")
        elif len(values) > 1:
            errors.append(f"文档头部字段「{key}」重复")
        elif not values[0][0]:
            errors.append(f"第 {values[0][1]} 行：头部字段「{key}」不能为空")

    design_type = None
    type_values = header_values.get("设计类型", [])
    if type_values:
        design_type = next((code for code, label in TYPE_LABELS.items()
                             if type_values[0][0] == label), None)
        if design_type is None:
            errors.append("设计类型必须填写「102 概要设计」「103 详细设计」或「106 架构设计」")
    if type_arg and design_type and type_arg != design_type:
        errors.append(f"设计类型不匹配：头部为 {design_type}，任务类型为 {type_arg}")
    if type_arg and not design_type:
        design_type = type_arg
    if not design_type and not type_arg:
        errors.append("无法识别设计类型，请在头部填写 102、103 或 106")

    for key, values in header_values.items():
        if not values:
            continue
        value, line = values[0]
        if key == "设计任务" and ("类型" in value or "状态" in value):
            errors.append("设计任务字段只填写任务编号，不填写类型或状态")
        if key == "更新时间":
            try:
                date.fromisoformat(value)
            except ValueError:
                errors.append(f"第 {line} 行：更新时间必须是有效的 YYYY-MM-DD 日期")

    for number, raw in enumerate(doc.lines, 1):
        if number in doc.fenced:
            continue
        for pattern, message in PLACEHOLDERS + FORBIDDEN:
            if re.search(pattern, raw):
                errors.append(f"第 {number} 行：{message}")
                break

    h1 = [heading for level, heading, _ in doc.headings if level == 1]
    if h1 != [title, "文档修改记录"]:
        errors.append("一级标题必须依次为设计标题和「文档修改记录」")
    h2 = [heading for level, heading, _ in doc.headings if level == 2]
    if h2 != CHAPTERS:
        errors.append("二级章节必须严格按统一模板保留第 1—11 章，标题、编号和顺序不得调整")
    for chapter, expected in SUBSECTIONS.items():
        index = find_heading(doc, 2, chapter)
        actual = [doc.headings[i][1] for i in doc.children(index)] if index is not None else []
        if actual != expected:
            errors.append(f"「{chapter}」的三级标题必须为：" + "、".join(expected))

    for chapter in CHAPTERS:
        index = find_heading(doc, 2, chapter)
        if index is None:
            continue
        body = doc.body(index)
        if section_is_na(body):
            if chapter not in NA_CHAPTERS:
                errors.append(f"「{chapter}」不允许填写“不涉及”")
            elif len(section_na_reason(body)) < 2:
                errors.append(f"「{chapter}」写“不涉及”时必须补充一句依据")
        elif not has_content(body):
            errors.append(f"「{chapter}」内容不能为空")

    change_headings = []
    change_heading_ids = []
    parent_chapter = None
    parent_subsection = None
    for index, (level, heading, line) in enumerate(doc.headings):
        if level == 2:
            parent_chapter = heading
            parent_subsection = None
        elif level == 3:
            parent_subsection = heading
        elif level == 4:
            if parent_chapter != CHAPTERS[2] or parent_subsection != "3.2 详细实现逻辑":
                errors.append(f"第 {line} 行：四级标题只允许在第 3.2 节使用 CHG 编号")
            match = re.match(r"^CHG-(\d{3})：\S.+$", heading)
            if not match:
                errors.append(f"第 {line} 行：变更项标题格式应为「CHG-001：变更项标题」")
            else:
                change_headings.append(int(match.group(1)))
                change_heading_ids.append(heading.split("：", 1)[0])
                if design_type == "103":
                    body_text = "\n".join(raw for _, raw in doc.body(index))
                    for required_label in ("定位", "输入与前置", "处理逻辑", "输出与副作用"):
                        if required_label not in body_text:
                            errors.append(f"第 {line} 行：103 详细设计的 {heading.split('：', 1)[0]} 缺少「{required_label}」")
        elif level > 4:
            errors.append(f"第 {line} 行：统一模板不使用五级及更深标题")
    if change_headings and change_headings != list(range(1, len(change_headings) + 1)):
        errors.append("3.2 节 CHG 编号须从 CHG-001 起连续递增")
    if design_type == "103" and not change_headings:
        errors.append("103 详细设计至少需要一个 CHG 变更项，并展开到模块/类/方法/配置/脚本粒度")

    actual_tables = doc.tables()
    change_table_header = ("变更编号", "仓库/模块", "文件路径（新增/修改）", "类/方法或配置项", "变更摘要")
    listed_changes = {
        row[0] for _, rows, _ in matching_tables(actual_tables, change_table_header)
        for row in rows if row and row[0].startswith("CHG-")
    }
    for change_id in change_heading_ids:
        if change_id not in listed_changes:
            errors.append(f"3.2 节变更项 {change_id} 未在 3.1 变更清单中登记")
    for expected in TABLE_HEADERS:
        matches = matching_tables(actual_tables, expected)
        if not matches:
            errors.append("缺少模板表格或表头不一致：「" + " | ".join(expected) + "」")
            continue
        for _, rows, line in matches:
            if not rows:
                errors.append(f"第 {line} 行：表格没有数据行；无内容写一行“无”")
            for row in rows:
                if len(row) != len(expected):
                    errors.append(f"第 {line} 行：表格「{' | '.join(expected)}」列数不正确")
                    break
                if any(cell == "" for cell in row):
                    errors.append(f"第 {line} 行：表格「{' | '.join(expected)}」存在空单元格")
                    break
    for _, rows, line in actual_tables:
        for row in rows:
            if any(cell == "" for cell in row):
                errors.append(f"第 {line} 行：表格存在空单元格（无内容写“无”）")
                break

    check_ids(errors, actual_tables,
              ("决策编号", "决策主题", "采用方案", "备选方案及放弃理由", "影响范围"),
              "ADR", "关键决策")
    check_ids(errors, actual_tables,
              ("变更编号", "仓库/模块", "文件路径（新增/修改）", "类/方法或配置项", "变更摘要"),
              "CHG", "变更项")
    check_ids(errors, actual_tables,
              ("异常编号", "异常/边界场景", "处理策略", "日志/告警与可观测点"),
              "EX", "异常")
    check_ids(errors, actual_tables,
              ("用例编号", "对应 AC", "验证类型（单测/集成/回归）", "测试数据与前置条件", "预期结果（可量化）"),
              "TC", "验证用例")
    check_ids(errors, actual_tables,
              ("风险编号", "风险描述", "缓解/降级措施", "回滚步骤"),
              "RISK", "风险")

    q_header = ("上游编号", "问题摘要", "当前状态（已确认/默认采用/仍阻塞）", "设计采用口径及依据")
    blocked = False
    for _, rows, line in matching_tables(actual_tables, q_header):
        for row in rows:
            if len(row) < 3 or row[0] == "无":
                continue
            if row[2] not in {"已确认", "默认采用", "仍阻塞"}:
                errors.append(f"第 {line} 行：上游待确认项状态只能是“已确认”“默认采用”或“仍阻塞”")
            if row[2] == "仍阻塞":
                blocked = True

    if record_index is None:
        errors.append("必须保留「文档修改记录」章节")
    else:
        record_tables = doc.tables(doc.body(record_index))
        if not record_tables or not record_tables[0][1]:
            errors.append("「文档修改记录」至少需要一行修订记录")

    if errors:
        print(f"设计方案（{design_type or '类型未知'}）格式校验未通过，共 {len(errors)} 处：")
        for error in errors:
            print("  -", error)
        return 1
    if blocked:
        print(f"设计方案（{design_type}）格式通过，但第 1.2 节存在“仍阻塞”的上游待确认项，不得回填或建单")
        return 3
    print(f"设计方案（{design_type}）格式校验通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
