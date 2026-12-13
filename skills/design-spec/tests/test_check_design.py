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
    text = re.sub(r"^> 填写说明.*\n?", "", text, flags=re.M)
    text = text.replace("【草稿 / 待确认（阻塞） / 可实施】", "可实施")
    text = text.replace("【新增/修改/删除/复用/不变】", "修改")
    text = text.replace("【修改/新增/删除】", "修改")
    text = text.replace("【填写 Q 编号；无则写“无”】", "Q-001")
    text = re.sub(r"【[^】]*】", "测试内容", text)
    text = text.replace("YYYY-MM-DD", "2026-12-12")
    return text


def two_changes(text):
    item1 = re.search(
        r"  - \*\*CHG-001\*\*.*?\n    - 改后：[^\n]*",
        text,
        re.S,
    ).group(0)
    item2 = item1.replace("CHG-001", "CHG-002")
    text = text.replace(item1, item1 + "\n" + item2)

    sec1 = re.search(r"### CHG-001：.*?(?=\n## 3\. )", text, re.S).group(0)
    sec2 = sec1.replace("CHG-001", "CHG-002")
    return text.replace(sec1, sec1 + "\n" + sec2)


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
            lambda text: text.replace("## 2. 怎么改", "## 2. 改动方案"),
            contains="2. 怎么改"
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
            ARCH,
            lambda text: text.replace(
                "| ADR-001 | 测试内容 | 测试内容 | 测试内容 | 测试内容 | 测试内容 |",
                "| ADR-001 | 测试内容 |  | 测试内容 | 测试内容 | 测试内容 |"
            ),
            contains="空单元格"
        )

    def test_detailed_tables_forbidden(self):
        self.assertFails(
            DETAILED,
            lambda text: text.replace(
                "## 3. 爆炸半径与不改范围",
                "## 3. 爆炸半径与不改范围\n\n| 列1 | 列2 |\n|---|---|\n| a | b |",
            ),
            contains="无表格格式",
        )

    def test_detailed_chg_numbering_and_cross_consistency(self):
        self.assertEqual(self.run_check(two_changes(fill(DETAILED)))[0], 0)

        # CHG-002 跳号成 CHG-003 应失败
        skipped = two_changes(fill(DETAILED)).replace("CHG-002", "CHG-003")
        code, output = self.run_check(skipped)
        self.assertEqual(code, 1, output)
        self.assertIn("连续递增", output)

        # 1. 改什么 与 2. 怎么改 不一致应失败
        mismatch = two_changes(fill(DETAILED)).replace(
            "\n### CHG-002：测试内容",
            "\n### CHG-002：测试内容",
        )
        mismatch = re.sub(r"\n### CHG-002：.*?(?=\n## 3\. )", "\n", mismatch, flags=re.S)
        code2, output2 = self.run_check(mismatch)
        self.assertEqual(code2, 1, output2)
        self.assertIn("缺少与「1. 改什么」对应的改动小节", output2)

        # 编号格式错误与重复编号
        self.assertFails(
            DETAILED,
            lambda text: text.replace("CHG-001", "CHG-01"),
            contains="编号格式错误",
        )
        duplicated = two_changes(fill(DETAILED)).replace("### CHG-002", "### CHG-001").replace(
            "  - **CHG-002**", "  - **CHG-001**"
        )
        code3, output3 = self.run_check(duplicated)
        self.assertEqual(code3, 1, output3)
        self.assertIn("编号重复", output3)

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
            "- 设计状态：可实施",
            "- 设计状态：待确认（阻塞）"
        ).replace(
            "| Q-001 | 测试内容 | 测试内容 | 测试内容 | 测试内容 |",
            "| Q-001 | 数据归属未确认 | 影响数据架构 | 产品方 | 待确认（阻塞） |"
        )
        code, output = self.run_check(blocked)
        self.assertEqual(code, 3, output)
        self.assertIn("待确认（阻塞）", output)

    def test_required_chapter_cannot_be_marked_not_applicable(self):
        self.assertFails(
            ARCH,
            lambda text: re.sub(
                r"(## 4\.1 应用架构总体视图\n\n).*?(?=\n## 4\.2)",
                r"\1不涉及：无\n",
                text,
                flags=re.S,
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
        text = re.sub(
            r"(## 3\.3 业务架构视图\n\n).*?(?=\n## 3\.4)",
            r"\1flowchart TD\n  A{业务判断} --> B[目标处理]\n",
            fill(ARCH),
            flags=re.S,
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

    def test_detailed_optional_blocking_and_status_gate(self):
        # 删除“阻塞与待确认”块应正常通过
        no_q = re.sub(
            r"- \*\*阻塞与待确认（无则删除本块）：\*\*.*?(?=\n## 2\. )",
            "",
            fill(DETAILED),
            flags=re.S,
        )
        code, output = self.run_check(no_q)
        self.assertEqual(code, 0, output)

        # 非法设计状态
        self.assertFails(
            DETAILED,
            lambda text: text.replace("- 设计状态：可实施", "- 设计状态：已完成"),
            contains="设计状态",
        )
        # 可实施 + 全角/半角阻塞 应报格式错误（exit 1）
        self.assertFails(
            DETAILED,
            lambda text: text.replace("- **Q-001**｜`测试内容`", "- **Q-001**｜`待确认（阻塞）`"),
            contains="须改为「待确认（阻塞）」",
        )
        self.assertFails(
            DETAILED,
            lambda text: text.replace("- **Q-001**｜`测试内容`", "- **Q-001**｜`待确认(阻塞)`"),
            contains="须改为「待确认（阻塞）」",
        )
        # 状态一致为 待确认（阻塞）时返回 exit 3
        blocked_half = fill(DETAILED).replace(
            "- 设计状态：可实施",
            "- 设计状态：待确认（阻塞）",
        ).replace(
            "- **Q-001**｜`测试内容`",
            "- **Q-001**｜`待确认(阻塞)`",
        )
        code3, output3 = self.run_check(blocked_half)
        self.assertEqual(code3, 3, output3)
        self.assertIn("待确认（阻塞）", output3)

        # 草稿状态门禁与 --allow-draft
        draft = fill(DETAILED).replace("- 设计状态：可实施", "- 设计状态：草稿")
        code_d, out_d = self.run_check(draft)
        self.assertEqual(code_d, 3, out_d)
        self.assertIn("草稿", out_d)
        code_ok, out_ok = self.run_check(draft, "--allow-draft")
        self.assertEqual(code_ok, 0, out_ok)

    def test_detailed_custom_prefix_missing_tc_and_ellipsis(self):
        self.assertFails(
            DETAILED,
            lambda text: text.replace("- **CHG-001**｜", "- **VERIFY-001**｜"),
            contains="不允许自造编号前缀",
        )
        self.assertFails(
            DETAILED,
            lambda text: text.replace("- **TC-001**｜", "- **VERIFY-001**｜"),
            contains="不符合 TC-001 规范",
        )
        self.assertFails(
            DETAILED,
            lambda text: re.sub(
                r"(## 4\. 怎么证明改对了\n\n).*?(?=\n## 5\. )",
                r"\1暂无验证。\n",
                text,
                flags=re.S,
            ),
            contains="至少需要一条 TC-001",
        )
        self.assertFails(
            DETAILED,
            lambda text: text.replace("- **目标：** 测试内容", "- **目标：** 见 [码:Foo.java:10]"),
            contains="[码:...]",
        )
        self.assertFails(
            DETAILED,
            lambda text: text.replace("- **精确位置：** `测试内容`", "- **精确位置：** `repo/.../Foo.java:10`"),
            contains=".../ 省略路径",
        )
        self.assertFails(
            DETAILED,
            lambda text: text.replace("- **精确位置：** `测试内容`", "- **精确位置：** `[待定位]`"),
            contains="[待定位]",
        )

    def test_confidence_warnings_printed_on_pass(self):
        text = fill(DETAILED).replace(
            "- **取舍依据：** 测试内容",
            "- **取舍依据：** [推断] 沿用基类分支",
        ).replace(
            "- **Q-001**｜`测试内容`",
            "- **Q-001**｜`默认采用`",
        )
        code, output = self.run_check(text)
        self.assertEqual(code, 0, output)
        self.assertIn("1 处 [推断]", output)
        self.assertIn("1 处「默认采用」", output)

    def test_102_and_106_design_status_and_draft_gate(self):
        for tmpl in (OUTLINE, ARCH):
            draft = fill(tmpl).replace("- 设计状态：可实施", "- 设计状态：草稿")
            code, output = self.run_check(draft)
            self.assertEqual(code, 3, output)
            self.assertIn("草稿", output)

            code_ok, output_ok = self.run_check(draft, "--allow-draft")
            self.assertEqual(code_ok, 0, output_ok)

            self.assertFails(
                tmpl,
                lambda text: text.replace("- 设计状态：可实施", "- 设计状态：已完成"),
                contains="设计状态",
            )
            self.assertFails(
                tmpl,
                lambda text: text.replace("测试内容", "[待定位]", 1),
                contains="[待定位]",
            )

    def test_102_optional_subtables_and_ui_not_applicable(self):
        text = fill(OUTLINE)
        text = re.sub(
            r"\*\*待确认事项（存在待确认时填写）：\*\*.*?(?=\n## 2\.2)",
            "",
            text,
            flags=re.S,
        )
        text = re.sub(
            r"\*\*关键设计决策（存在取舍时填写）：\*\*.*?(?=\n## 2\.3)",
            "",
            text,
            flags=re.S,
        )
        text = re.sub(
            r"(## 6\.1 用户界面\n\n).*?(?=\n## 6\.2)",
            r"\1不涉及：纯后端计算引擎改造，无页面交互变更。\n",
            text,
            flags=re.S,
        )
        code, output = self.run_check(text)
        self.assertEqual(code, 0, output)

    def test_106_optional_subtables_in_chapter11(self):
        text = fill(ARCH)
        text = re.sub(
            r"\*\*关键架构决策（存在架构取舍时填写）：\*\*.*?(?=\n## 11\.2)",
            "本次沿用既有架构决策，无新增取舍。\n",
            text,
            flags=re.S,
        )
        text = re.sub(
            r"\*\*架构风险（存在未消除风险时填写）：\*\*.*?(?=\n## 11\.3)",
            "无新增残余架构风险。\n",
            text,
            flags=re.S,
        )
        text = re.sub(
            r"\*\*架构待确认事项（存在待确认时填写）：\*\*.*?(?=\n# 12)",
            "无待确认架构事项。\n",
            text,
            flags=re.S,
        )
        code, output = self.run_check(text)
        self.assertEqual(code, 0, output)

        self.assertFails(
            ARCH,
            lambda t: t.replace("| Q-001 |", "| ISSUE-001 |"),
            contains="不符合 Q-001 规范",
        )

    def test_detailed_code_change_requires_diff_block(self):
        # 删掉 ```diff 块（即使带 mermaid）应报错
        no_diff = re.sub(
            r"```diff.*?```",
            "```mermaid\nflowchart TD\n  A-->B\n```",
            fill(DETAILED),
            flags=re.S,
        )
        code, output = self.run_check(no_diff)
        self.assertEqual(code, 1, output)
        self.assertIn("diff 对照块", output)

        # 使用 ```java 块同样通过
        java_block = fill(DETAILED).replace("```diff", "```java")
        code3, output3 = self.run_check(java_block)
        self.assertEqual(code3, 0, output3)


if __name__ == "__main__":
    unittest.main()
