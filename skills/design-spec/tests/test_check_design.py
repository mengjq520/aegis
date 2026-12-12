import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).parents[1]
CHECK = ROOT / "scripts/check_design.py"
TEMPLATE = ROOT / "references/design-solution-template.md"


def fill(dtype="103"):
    text = TEMPLATE.read_text(encoding="utf-8")
    text = re.sub(r"<!--.*?-->\s*", "", text, flags=re.S)
    text = "\n".join(line for line in text.splitlines() if not line.startswith("> 填充说明"))
    text = text.replace("{设计标题}", "订单清算改造")
    text = text.replace("{变更项标题}", "新增规则校验")
    text = re.sub(r"【[^】]*】", "测试内容", text)
    text = text.replace("YYYY-MM-DD", "2026-12-12")
    text = text.replace("- 设计类型：测试内容", f"- 设计类型：{dtype} " + {
        "102": "概要设计", "103": "详细设计", "106": "架构设计"
    }[dtype])
    text = text.replace(
        "| Q-1 | 测试内容 | 测试内容 | 测试内容 |",
        "| Q-1 | 上游问题 | 已确认 | 按权威需求采用 |"
    )
    return text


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
        return result.returncode, result.stdout

    def test_unified_template_passes_for_all_types(self):
        for dtype in ("102", "103", "106"):
            code, output = self.run_check(fill(dtype))
            self.assertEqual(code, 0, output)

    def test_raw_template_rejected(self):
        code, output = self.run_check(TEMPLATE.read_text(encoding="utf-8"))
        self.assertEqual(code, 1, output)

    def test_fixed_chapter_structure(self):
        text = fill("102")
        changed = text.replace(
            "## 6. 接口与契约设计", "## 6. 接口契约设计"
        )
        code, output = self.run_check(changed)
        self.assertEqual(code, 1)
        self.assertIn("第 1—11 章", output)

    def test_subsection_structure(self):
        text = fill("102").replace(
            "### 2.2 关键设计决策与取舍",
            "### 2.2 设计决策"
        )
        code, output = self.run_check(text)
        self.assertEqual(code, 1)
        self.assertIn("三级标题", output)

    def test_required_table_header_and_empty_cells(self):
        text = fill("102").replace(
            "| 需求/规则编号 | 需求摘要 | 本方案实现方式（代码/配置/脚本） | 对应变更项 | 对应验收 |",
            "| 需求编号 | 需求摘要 | 本方案实现方式（代码/配置/脚本） | 对应变更项 | 对应验收 |"
        )
        code, output = self.run_check(text)
        self.assertEqual(code, 1)
        self.assertIn("缺少模板表格", output)

        text = fill("102").replace(
            "| FR-001 / BR-001 | 测试内容 | 测试内容 | CHG-001 | AC-1 |",
            "| FR-001 / BR-001 | 测试内容 |  | CHG-001 | AC-1 |"
        )
        code, output = self.run_check(text)
        self.assertEqual(code, 1)
        self.assertIn("空单元格", output)

    def test_header_and_type_validation(self):
        text = fill("106").replace(
            "- 设计类型：106 架构设计",
            "- 设计类型：103 详细设计"
        )
        code, output = self.run_check(text, "--type", "106")
        self.assertEqual(code, 1)
        self.assertIn("设计类型不匹配", output)

        text = fill("102").replace(
            "- 更新时间：2026-12-12",
            "- 更新时间：2026/12/12"
        )
        code, output = self.run_check(text)
        self.assertEqual(code, 1)
        self.assertIn("更新时间", output)

    def test_only_chapters_4_5_6_8_can_be_not_applicable(self):
        text = fill("106").replace(
            "测试内容",
            "不涉及：本次设计不包含计算逻辑",
            1
        )
        # 第一处测试内容位于文档修改记录，因此在第 4 章直接替换。
        text = fill("106").replace(
            "## 4. 核心算法与口径实现\n\n测试内容",
            "## 4. 核心算法与口径实现\n\n不涉及：本次仅调整数据展示，无计算公式"
        )
        self.assertEqual(self.run_check(text)[0], 0)

        text = fill("106").replace(
            "## 2. 方案综述与关键决策\n\n### 2.1 整体思路与核心流程\n\n测试内容",
            "## 2. 方案综述与关键决策\n\n不涉及：无"
        )
        code, output = self.run_check(text)
        self.assertEqual(code, 1)
        self.assertIn("不允许填写", output)

    def test_blocking_upstream_question(self):
        text = fill("102").replace(
            "| Q-1 | 上游问题 | 已确认 | 按权威需求采用 |",
            "| Q-1 | 上游问题 | 仍阻塞 | 影响设计范围，尚未裁定 |"
        )
        code, output = self.run_check(text)
        self.assertEqual(code, 3, output)
        self.assertIn("仍阻塞", output)

    def test_detailed_design_requires_change_detail(self):
        text = fill("103")
        text = re.sub(
            r"#### CHG-001：新增规则校验.*?(?=\n## 4\.)",
            "",
            text,
            flags=re.S
        )
        code, output = self.run_check(text)
        self.assertEqual(code, 1)
        self.assertIn("至少需要一个 CHG", output)

    def test_summary_and_architecture_can_use_higher_level_detail(self):
        text = fill("102")
        text = re.sub(
            r"#### CHG-001：新增规则校验.*?(?=\n## 4\.)",
            "模块职责、核心流程和接口边界说明。",
            text,
            flags=re.S
        )
        self.assertEqual(self.run_check(text)[0], 0)

        text = fill("106")
        text = re.sub(
            r"#### CHG-001：新增规则校验.*?(?=\n## 4\.)",
            "架构层变更摘要。",
            text,
            flags=re.S
        )
        self.assertEqual(self.run_check(text)[0], 0)

    def test_template_notes_must_be_removed(self):
        text = fill("102").replace(
            "### 2.1 整体思路与核心流程",
            "### 2.1 整体思路与核心流程\n\n> 填充说明：定稿前删除"
        )
        code, output = self.run_check(text)
        self.assertEqual(code, 1)
        self.assertIn("填充说明", output)

    def test_document_change_record_must_remain(self):
        text = fill("102").replace("# 文档修改记录", "# 修改记录")
        code, output = self.run_check(text)
        self.assertEqual(code, 1)
        self.assertIn("文档修改记录", output)


if __name__ == "__main__":
    unittest.main()
