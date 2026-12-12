import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).parents[1]
CHECK = ROOT / "scripts/check_design.py"
REFS = ROOT / "references"
OUTLINE = "design-102-outline-template.md"
DETAILED = "design-103-detailed-template.md"
ARCH = "design-106-architecture-template.md"


def fill(name):
    """把模板填成可校验样例，不改变章节和表头。"""
    text = (REFS / name).read_text(encoding="utf-8")
    text = re.sub(r"【[^】]*】", "测试内容", text)
    text = text.replace("YYYY-MM-DD", "2026-12-12")
    text = text.replace("（模块编号：测试内容）", "（模块编号：M-001）")
    return text


def two_modules(text):
    module = re.search(r"## 2\.1 .*?(?=\n# 3)", text, re.S).group(0)
    second = module.replace("2.1", "2.2").replace("M-001", "M-002")
    for prefix in ("CHG", "ADR", "TC", "Q"):
        second = second.replace(f"{prefix}-001", f"{prefix}-002")
    return text.replace(module, module + "\n\n" + second)


class CheckDesignTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def run_check(self, text, *extra):
        path = Path(self.tmp.name) / "technical-design.md"
        path.write_text(text, encoding="utf-8")
        result = subprocess.run(
            [sys.executable, str(CHECK), str(path), *extra],
            capture_output=True, text=True
        )
        return result.returncode, result.stdout + result.stderr

    def assertFails(self, name, mutate, code=1, contains=None):
        result, output = self.run_check(mutate(fill(name)))
        self.assertEqual(result, code, output)
        if contains:
            self.assertIn(contains, output)

    def test_filled_three_templates_pass(self):
        for name in (OUTLINE, DETAILED, ARCH):
            code, output = self.run_check(fill(name))
            self.assertEqual(code, 0, f"{name}\n{output}")

    def test_raw_templates_rejected(self):
        for name in (OUTLINE, DETAILED, ARCH):
            raw = (REFS / name).read_text(encoding="utf-8")
            self.assertEqual(self.run_check(raw)[0], 1, name)

    def test_type_specific_template_and_header(self):
        self.assertFails(
            ARCH,
            lambda text: text.replace(
                "- 设计类型：106 架构设计",
                "- 设计类型：103 详细设计"
            ),
            contains="头部设计类型"
        )
        self.assertFails(
            ARCH,
            lambda text: text.replace(
                "- 架构基线：测试内容",
                "- 代码基线：测试内容"
            ),
            contains="架构基线"
        )
        self.assertFails(
            OUTLINE,
            lambda text: text.replace("- 需求编号：测试内容\n", ""),
            contains="需求编号"
        )
        self.assertFails(
            ARCH,
            lambda text: text.replace("- 编制日期：2026-12-12", "- 编制日期：2026/12/12"),
            contains="编制日期"
        )

    def test_cli_type_mismatch(self):
        code, output = self.run_check(fill(ARCH), "--type", "102")
        self.assertEqual(code, 1)
        self.assertIn("类型不符", output)

    def test_structure_and_heading_drift_rejected(self):
        self.assertFails(
            ARCH,
            lambda text: text.replace("## 6.2 技术栈与组件选型", "## 6.2 技术选择"),
            contains="6.2"
        )
        self.assertFails(
            OUTLINE,
            lambda text: text.replace("## 2.4 模块与需求对应表", "## 2.4 模块与功能对应表"),
            contains="2.4"
        )
        self.assertFails(
            DETAILED,
            lambda text: text.replace("### 2.1.4 逻辑控制", "### 2.1.4 处理逻辑"),
            contains="2.1.4"
        )

    def test_table_headers_and_empty_cells(self):
        self.assertFails(
            OUTLINE,
            lambda text: text.replace(
                "| 模块编号 | 模块/子系统 | 子模块 | 关联需求编号 | 变更类型 | 本次设计响应/变化 |",
                "| 模块编号 | 模块/子系统 | 子模块 | 需求编号 | 变更类型 | 本次设计响应/变化 |"
            ),
            contains="缺少模板表格"
        )
        self.assertFails(
            DETAILED,
            lambda text: text.replace(
                "| 修改编号 | 修改动作 | 修改对象（文件/类/方法/接口/SQL/配置） | 当前行为及代码依据 | 目标行为/具体修改 | 保留不变的行为 | 关联需求编号 |",
                "| 修改编号 | 修改动作 | 修改对象 | 当前行为及代码依据 | 目标行为/具体修改 | 保留不变的行为 | 关联需求编号 |"
            ),
            contains="缺少模板表格"
        )
        self.assertFails(
            ARCH,
            lambda text: text.replace(
                "| ADR-001 | 测试内容 | 测试内容 | 测试内容 | 测试内容 | 测试内容 |",
                "| ADR-001 | 测试内容 |  | 测试内容 | 测试内容 | 测试内容 |"
            ),
            contains="空单元格"
        )

    def test_optional_sections_and_required_sections(self):
        text = fill(DETAILED)
        text = re.sub(r"### 2\.1\.6 .*?(?=\n### 2\.1\.7)", "", text, flags=re.S)
        self.assertEqual(self.run_check(text)[0], 0)

        self.assertFails(
            DETAILED,
            lambda text: re.sub(r"### 2\.1\.3 .*?(?=\n### 2\.1\.4)", "", text, flags=re.S),
            contains="2.1.3"
        )

    def test_detailed_module_numbering_and_multiple_modules(self):
        self.assertEqual(self.run_check(two_modules(fill(DETAILED)))[0], 0)
        self.assertFails(
            DETAILED,
            lambda text: two_modules(text).replace("## 2.2", "## 2.3").replace("### 2.2.", "### 2.3."),
            contains="连续"
        )

    def test_design_identifiers_are_valid_and_unique(self):
        self.assertFails(
            DETAILED,
            lambda text: text.replace("CHG-001", "CHG-01"),
            contains="编号格式错误"
        )
        duplicated = two_modules(fill(DETAILED)).replace("CHG-002", "CHG-001")
        code, output = self.run_check(duplicated)
        self.assertEqual(code, 1, output)
        self.assertIn("编号重复", output)

    def test_architecture_optional_scope_and_blocking_question(self):
        text = fill(ARCH)
        text = re.sub(
            r"(## 8\.4 .*?\n\n).*?(?=\n# 9)",
            r"\1不涉及：本次不调整多中心或容灾部署，沿用现有部署基线。\n",
            text,
            flags=re.S
        )
        self.assertEqual(self.run_check(text)[0], 0)

        blocked = fill(ARCH).replace(
            "| Q-001 | 测试内容 | 测试内容 | 测试内容 | 测试内容 |",
            "| Q-001 | 数据归属未确认 | 影响数据架构 | 产品方 | 待确认（阻塞） |"
        )
        code, output = self.run_check(blocked)
        self.assertEqual(code, 3, output)
        self.assertIn("待确认（阻塞）", output)

    def test_required_chapter_cannot_be_marked_not_applicable(self):
        self.assertFails(
            ARCH,
            lambda text: text.replace(
                "## 4.1 应用架构总体视图\n\n给出应用架构图",
                "## 4.1 应用架构总体视图\n\n不涉及：无"
            ),
            contains="不得写"
        )

    def test_forbidden_content_and_template_placeholders(self):
        self.assertFails(
            OUTLINE,
            lambda text: text.replace(
                "## 2.2 系统分析",
                "## 2.2 系统分析\n\n> 填写说明：不得保留"
            ),
            contains="填写说明"
        )
        self.assertFails(
            ARCH,
            lambda text: text.replace(
                "## 2.1 架构设计目标",
                "## 2.1 架构设计目标\n\n[已核实] 见当前代码"
            ),
            contains="已核实"
        )
        self.assertFails(
            OUTLINE,
            lambda text: text.replace(
                "## 2.2 系统分析",
                "## 2.2 系统分析\n\nrecovery_manifest"
            ),
            contains="运行记录"
        )

    def test_mermaid_braces_are_not_placeholders(self):
        text = fill(ARCH).replace(
            "## 3.3 业务架构视图\n\n给出本次涉及的业务域",
            "## 3.3 业务架构视图\n\nflowchart TD\n  A{业务判断} --> B[目标处理]\n\n给出本次涉及的业务域"
        )
        self.assertEqual(self.run_check(text)[0], 0)

    def test_document_change_record_required(self):
        text = fill(OUTLINE).replace(
            "| V1.0 | 测试内容 | 初稿 | 测试内容 | 2026-12-12 |",
            ""
        )
        code, output = self.run_check(text)
        self.assertEqual(code, 1, output)
        self.assertIn("文档修改记录", output)


if __name__ == "__main__":
    unittest.main()
