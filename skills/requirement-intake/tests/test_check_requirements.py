import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).parents[1]
TEMPLATE = ROOT / "references/requirements-template.md"
CHECKER = ROOT / "scripts/check_requirements.py"


def filled_template():
    text = TEMPLATE.read_text(encoding="utf-8")
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"^> 填充说明.*$", "", text, flags=re.M)
    text = re.sub(r"【[^】]*】", "已填写", text)
    text = text.replace("{需求标题}", "示例需求")
    text = text.replace("YYYY-MM-DD", "2026-12-12")
    text = text.replace("<名称>", "需求附件")
    text = text.replace("<附件ID>", "123")
    tick = chr(96)
    confidence_example = (
        "阻塞 " + tick + "X" + tick + " 项 / 假设 " + tick + "Y" + tick
        + " 项 / 推断 " + tick + "Z" + tick + " 项"
    )
    text = text.replace(
        confidence_example,
        "阻塞 0 项 / 假设 0 项 / 推断 0 项",
    )
    text = re.sub(r"(置信度概览.*?推断 0 项)已填写", r"\1", text)
    text = text.replace(
        "- **下游准入许可**：已填写",
        "- **下游准入许可**：可直接进入 102/103/106 设计",
    )
    text = text.replace("- **关键阻塞索引**：已填写", "- **关键阻塞索引**：无")
    text = text.replace("无 或 Q-1(短名)", "无")
    text = text.replace("已获取 / 缺失", "已获取")
    text = text.replace("[源/码/Q-x]", "[源:需求单]")
    text = text.replace("已确定 / [假设:Q-x] / [阻塞:Q-x]", "已确定")
    text = text.replace(
        "102 概要设计 / 103 详细设计 / 106 架构设计（选一）",
        "102 概要设计",
    )
    return text


class RequirementTemplateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def run_checker(self, text):
        path = Path(self.tmp.name) / "requirements.md"
        path.write_text(text, encoding="utf-8")
        result = subprocess.run(
            [sys.executable, str(CHECKER), str(path)],
            capture_output=True,
            text=True,
        )
        return result.returncode, result.stdout + result.stderr

    def assert_rejected(self, mutate, message):
        code, output = self.run_checker(mutate(filled_template()))
        self.assertEqual(code, 1, output)
        self.assertIn(message, output)

    def test_filled_template_passes(self):
        code, output = self.run_checker(filled_template())
        self.assertEqual(code, 0, output)

    def test_unfilled_template_is_rejected(self):
        code, output = self.run_checker(TEMPLATE.read_text(encoding="utf-8"))
        self.assertEqual(code, 1)
        self.assertIn("模板填充规则注释块", output)

    def test_all_thirteen_chapters_are_fixed(self):
        self.assert_rejected(
            lambda text: text.replace("## 4. 业务需求", "## 4. 业务分析"),
            "章节 4 标题必须为",
        )

    def test_summary_gate_requires_integer_confidence_counts(self):
        self.assert_rejected(
            lambda text: text.replace(
                "阻塞 0 项 / 假设 0 项 / 推断 0 项",
                "阻塞 若干项 / 假设 0 项 / 推断 0 项",
            ),
            "置信度概览必须",
        )

    def test_summary_requires_downstream_admission(self):
        self.assert_rejected(
            lambda text: text.replace(
                "可直接进入 102/103/106 设计",
                "待定",
            ),
            "下游准入许可必须明确选择",
        )

    def test_tables_are_limited_to_five_columns(self):
        self.assert_rejected(
            lambda text: text.replace(
                "| 来源 | 提炼要点 | 状态（已获取/缺失） |",
                "| 来源 | 提炼要点 | 状态 | 备注 | 责任人 | 第六列 |",
            ),
            "最多允许 5 列",
        )

    def test_code_baseline_is_only_allowed_in_chapter_ten(self):
        self.assert_rejected(
            lambda text: text.replace(
                "## 3. 范围与非目标",
                "## 3. 范围与非目标\n\n代码依据基线：repo / branch / commit",
            ),
            "代码依据基线只能填写在第 10 章",
        )

    def test_implementation_anchors_are_only_allowed_in_chapter_ten(self):
        self.assert_rejected(
            lambda text: text.replace(
                "## 5. 功能需求",
                "## 5. 功能需求\n\nOrderService.java:42",
            ),
            "实现现状锚点",
        )

    def test_optional_data_interface_quality_sections_need_reason(self):
        for heading in (
            "## 6. 数据需求",
            "## 7. 接口需求",
            "## 8. 非功能需求",
        ):
            text = filled_template()
            start = text.index(heading) + len(heading)
            match = re.search(r"^## \d+\. ", text[start:], re.M)
            end = start + match.start() if match else len(text)
            text = text[:start] + "\n\n" + text[end:]
            code, output = self.run_checker(text)
            self.assertEqual(code, 1, f"{heading}\n{output}")

    def test_design_type_must_select_exactly_one(self):
        self.assert_rejected(
            lambda text: text.replace(
                "| 102 概要设计 | 已填写 | 已填写 |",
                "| 102 概要设计 / 103 详细设计 | 已填写 | 已填写 |",
            ),
            "必须且只能选择一种设计类型",
        )

    def test_malformed_business_rule_id_is_rejected(self):
        self.assert_rejected(
            lambda text: text.replace("| BR-001 |", "| BR-01 |"),
            "业务规则编号格式错误",
        )

    def test_duplicate_acceptance_id_is_rejected(self):
        text = filled_template().replace("| AC-1 |", "| AC-1 |\n| AC-1 |")
        code, output = self.run_checker(text)
        self.assertEqual(code, 1, output)
        self.assertIn("验收编号重复", output)

    def test_filler_instructions_must_be_removed(self):
        self.assert_rejected(
            lambda text: text.replace(
                "## 2. 需求来源与附件核验",
                "## 2. 需求来源与附件核验\n\n> 填充说明：不要保留",
            ),
            "删除所有“> 填充说明”行",
        )


if __name__ == "__main__":
    unittest.main()
