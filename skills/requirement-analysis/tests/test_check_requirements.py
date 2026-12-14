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
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S).lstrip()
    text = re.sub(r"^> 填充说明.*$", "", text, flags=re.M)
    text = re.sub(r"【[^】]*】", "已填写", text)
    text = text.replace("{需求标题}", "示例需求")
    text = text.replace("YYYY-MM-DD", "2026-12-12")
    text = text.replace("<名称>", "需求附件")
    text = text.replace("<附件ID>", "123")
    text = re.sub(
        r"^(- \*\*置信度概览\*\*：).*?$",
        r"\1阻塞 0 项 / 假设 0 项 / 推断 0 项",
        text,
        flags=re.M,
    )
    text = text.replace(
        "- **下游准入许可**：已填写",
        "- **下游准入许可**：可直接进入 102/103/106 设计",
    )
    text = text.replace("- **关键阻塞索引**：已填写", "- **关键阻塞索引**：无")
    text = text.replace("无 或 Q-1(短名)", "无")
    text = text.replace("| 待确认（阻塞） | — |", "| 已确认 | 已填写 |")
    text = text.replace("已获取 / 缺失", "已获取")
    text = text.replace("| 附件「需求附件」（ID 123） | 已填写 |", "| 附件「需求附件」（ID 123） | 已填写 [原件:docs/需求附件.pdf] |")
    text = text.replace("**代码依据基线**：已填写", "**代码依据基线**：repo / develop / abc1234；目标版本未核验")
    text = text.replace("[源/码/Q-x]", "[源:需求单]")
    text = text.replace("| E-01 | 已填写 | 已填写 | 已填写 | 已填写 |", "| E-01 | 现状示例 | 代码 OrderService#find | src/OrderService.java:42 | 参考版本 |")
    text = text.replace("已确定 / [假设:Q-x] / [阻塞:Q-x]", "已确定")
    text = text.replace(
        "102 概要设计 / 103 详细设计 / 106 架构设计（选一）",
        "102 概要设计",
    )
    # The example has no inferred statements; remove the optional inference placeholder.
    text = re.sub(r"^\[推断\] .*\n", "", text, flags=re.M)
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

    def test_image_claim_needs_original_locator(self):
        self.assert_rejected(
            lambda text: text.replace("[原件:docs/需求附件.pdf]", ""),
            "声明已获取但缺少原件位置",
        )

    def test_baseline_needs_explicit_target_status(self):
        self.assert_rejected(
            lambda text: text.replace("；目标版本未核验", ""),
            "代码依据基线必须明确且唯一声明",
        )

    def test_assumption_format_does_not_require_fixed_semantic_phrase(self):
        text = filled_template().replace("| 已确认 | 已填写 |", "| 默认采用 | 文案顺序可调整，业务输出不变（需求单描述） |")
        text = text.replace("假设 0 项", "假设 1 项")
        code, output = self.run_checker(text)
        self.assertEqual(code, 0, output)
        self.assertIn("不证明", output)

    def test_assumption_count_still_matches_question_rows(self):
        text = filled_template().replace("| 已确认 | 已填写 |", "| 默认采用 | 文案顺序可调整，业务输出不变（需求单描述） |")
        code, output = self.run_checker(text)
        self.assertEqual(code, 1, output)
        self.assertIn("执行摘要假设数量与第 12 章默认采用事项不一致", output)

    def test_evidence_reference_resolves_to_chapter_ten(self):
        text = filled_template().replace("## 4. 业务需求", "## 4. 业务需求\n\n按规则处理 [E-01]")
        code, output = self.run_checker(text)
        self.assertEqual(code, 0, output)

    def test_unknown_evidence_reference_is_rejected(self):
        self.assert_rejected(
            lambda text: text.replace("## 4. 业务需求", "## 4. 业务需求\n\n按规则处理 [E-99]"),
            "引用未登记证据 E-99",
        )

    def test_duplicate_evidence_id_is_rejected(self):
        self.assert_rejected(
            lambda text: text.replace("| E-01 | 现状示例", "| E-01 | 现状示例 | 原件 | 路径 | 限制 |\n| E-01 | 现状示例"),
            "证据编号重复",
        )

    def test_missing_task_description_row_is_rejected(self):
        self.assert_rejected(
            lambda text: re.sub(r"^\| 当前任务描述 .*\n", "", text, flags=re.M),
            "独立登记当前任务描述",
        )

    def test_code_source_must_move_to_evidence_not_be_relabelled(self):
        self.assert_rejected(
            lambda text: text.replace("## 4. 业务需求", "## 4. 业务需求\n\n按规则处理 [码:Constants.MAP]"),
            "不得改成设计或业务出处",
        )

    def test_assumption_tag_anywhere_cannot_refer_to_blocker(self):
        text = filled_template().replace("| 已确认 | 已填写 |", "| 待确认（阻塞） | — |")
        text = text.replace("阻塞 0 项", "阻塞 1 项")
        text = text.replace("可直接进入 102/103/106 设计", "仅可出框架草案，阻塞项闭环前禁止定稿编码")
        text = text.replace("关键阻塞索引**：无", "关键阻塞索引**：Q-1(口径待定)")
        text = text.replace("## 4. 业务需求", "## 4. 业务需求\n\n```text\n[假设:Q-1(口径待定)]\n```")
        code, output = self.run_checker(text)
        self.assertEqual(code, 1, output)
        self.assertIn("不得将阻塞项 Q-1 标为假设", output)

    def test_bold_no_scope_cannot_hide_other_requirements(self):
        def mutate(text):
            start = text.index("## 8. 非功能需求") + len("## 8. 非功能需求")
            end = text.index("## 9. 异常及边界场景")
            return text[:start] + "\n\n**不涉及：无新增要求**\n\n- 兼容性要求\n\n" + text[end:]
        self.assert_rejected(mutate, "不得同时填写实际需求")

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

    def test_summary_cannot_declare_both_admissions(self):
        self.assert_rejected(
            lambda text: text.replace("可直接进入 102/103/106 设计",
                                      "可直接进入 102/103/106 设计 / 仅可出框架草案，阻塞项闭环前禁止定稿编码"),
            "下游准入许可必须明确选择",
        )

    def test_confirmed_or_assumed_question_needs_basis(self):
        for state in ("已确认", "默认采用"):
            text = filled_template().replace("| 已确认 | 已填写 |", f"| {state} | — |")
            if state == "默认采用":
                text = text.replace("假设 0 项", "假设 1 项")
            code, output = self.run_checker(text)
            self.assertEqual(code, 1, output)
            self.assertIn("缺少裁决依据", output)

    def test_acceptance_cannot_claim_both_confirmed_and_blocked(self):
        text = self.blocked_dependency_draft()
        text = text.replace("| BR-001(短名) / AC-1(短名) | 无 |", "| BR-001(短名) / AC-1(短名) | Q-1 |")
        text = text.replace("| BR-001(短名) / FR-001(短名) | 已确定 |", "| BR-001(短名) / FR-001(短名) | 已确定 / [阻塞:Q-1] |")
        code, output = self.run_checker(text)
        self.assertEqual(code, 1, output)
        self.assertIn("确定性状态不得同时声明", output)

    def test_acceptance_requires_explicit_certainty(self):
        self.assert_rejected(
            lambda text: text.replace("| BR-001(短名) / FR-001(短名) | 已确定 |",
                                      "| BR-001(短名) / FR-001(短名) | |"),
            "确定性状态缺少明确标记",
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

    def test_question_header_order_is_validated(self):
        self.assert_rejected(
            lambda text: text.replace("| 状态 | 默认采用值及依据 |", "| 默认采用值及依据 | 状态 |"),
            "表头及列顺序",
        )

    def test_no_scope_cannot_contain_actual_requirements(self):
        def mutate(text):
            start = text.index("## 6. 数据需求") + len("## 6. 数据需求")
            end = text.index("## 7. 接口需求")
            return text[:start] + "\n\n不涉及：不改表结构\n\n| 载体 | 用途 |\n|---|---|\n| 持仓 | 读取 |\n\n" + text[end:]
        self.assert_rejected(mutate, "不得同时填写实际需求")

    def test_blocked_question_cannot_have_ready_summary(self):
        text = filled_template().replace("| 已确认 | 已填写 |", "| 待确认（阻塞） | — |")
        code, output = self.run_checker(text)
        self.assertEqual(code, 1, output)
        self.assertIn("阻塞数量与第 12 章", output)
        self.assertIn("不得声明可直接进入设计", output)
        self.assertIn("关键阻塞索引与第 12 章", output)

    def test_consistent_blocked_draft_passes_format(self):
        text = filled_template().replace("| 已确认 | 已填写 |", "| 待确认（阻塞） | — |")
        text = text.replace("阻塞 0 项", "阻塞 1 项")
        text = text.replace("可直接进入 102/103/106 设计", "仅可出框架草案，阻塞项闭环前禁止定稿编码")
        text = text.replace("关键阻塞索引**：无", "关键阻塞索引**：Q-1(口径待定)")
        code, output = self.run_checker(text)
        self.assertEqual(code, 0, output)

    def blocked_dependency_draft(self):
        text = filled_template().replace("| 已确认 | 已填写 |", "| 待确认（阻塞） | — |")
        text = text.replace("阻塞 0 项", "阻塞 1 项")
        text = text.replace("可直接进入 102/103/106 设计", "仅可出框架草案，阻塞项闭环前禁止定稿编码")
        text = text.replace("关键阻塞索引**：无", "关键阻塞索引**：Q-1(口径待定)")
        text = text.replace("| Q-1 | 已填写 | 已填写 |", "| Q-1 | 已填写 | FR-001、AC-1 |")
        return text

    def test_blocked_dependency_requires_fr_and_ac_propagation(self):
        code, output = self.run_checker(self.blocked_dependency_draft())
        self.assertEqual(code, 1, output)
        self.assertIn("Q-1 阻塞未传播到 FR-001", output)
        self.assertIn("Q-1 阻塞未传播到 AC-1", output)

    def test_explicit_blocked_dependency_is_valid(self):
        text = self.blocked_dependency_draft()
        text = text.replace("| BR-001(短名) / AC-1(短名) | 无 |", "| BR-001(短名) / AC-1(短名) | Q-1(口径待定) |")
        text = text.replace("| BR-001(短名) / FR-001(短名) | 已确定 |", "| BR-001(短名) / FR-001(短名) | [阻塞:Q-1(口径待定)] |")
        code, output = self.run_checker(text)
        self.assertEqual(code, 0, output)

    def test_blocked_dependency_must_reference_existing_ids(self):
        text = self.blocked_dependency_draft().replace("| FR-001、AC-1 |", "| FR-999、AC-99 |")
        code, output = self.run_checker(text)
        self.assertEqual(code, 1, output)
        self.assertIn("Q-1 引用不存在的功能 FR-999", output)
        self.assertIn("Q-1 引用不存在的验收 AC-99", output)

    def test_acceptance_cannot_claim_nonexistent_blocker(self):
        self.assert_rejected(
            lambda text: text.replace("| BR-001(短名) / FR-001(短名) | 已确定 |", "| BR-001(短名) / FR-001(短名) | [阻塞:Q-99] |"),
            "AC-1 引用未登记为阻塞的 Q-99",
        )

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


    def test_inference_count_includes_formula_blocks(self):
        text = filled_template().replace("## 4. 业务需求", "## 4. 业务需求\n\n"+chr(96)*3+"text\n[推断] 示例结论\n"+chr(96)*3)
        code, output = self.run_checker(text)
        self.assertEqual(code, 1, output)
        self.assertIn("执行摘要推断数量与正文标记不一致", output)
        code, output = self.run_checker(text.replace("推断 0 项", "推断 1 项"))
        self.assertEqual(code, 0, output)

    def test_reverse_blocked_dependencies_must_be_declared(self):
        text = self.blocked_dependency_draft().replace("| FR-001、AC-1 |", "| 影响未知 |")
        text = text.replace("| BR-001(短名) / AC-1(短名) | 无 |", "| BR-001(短名) / AC-1(短名) | Q-1(口径待定) |")
        text = text.replace("| BR-001(短名) / FR-001(短名) | 已确定 |", "| BR-001(短名) / FR-001(短名) | [阻塞:Q-1] |")
        code, output = self.run_checker(text)
        self.assertEqual(code, 1, output)
        self.assertIn("FR-001 依赖 Q-1 但第 12 章未登记该功能", output)
        self.assertIn("AC-1 依赖 Q-1 但第 12 章未登记该验收", output)

    def test_assumption_dependencies_are_bidirectional(self):
        text = filled_template().replace("| 已确认 | 已填写 |", "| 默认采用 | 示例顺序可逆且输出不变 |")
        text = text.replace("假设 0 项", "假设 1 项")
        text = text.replace("| Q-1 | 已填写 | 已填写 |", "| Q-1 | 已填写 | FR-001、AC-1 |")
        code, output = self.run_checker(text)
        self.assertEqual(code, 1, output)
        self.assertIn("Q-1 假设未传播到 FR-001", output)
        self.assertIn("Q-1 假设未传播到 AC-1", output)
        text = text.replace("| BR-001(短名) / AC-1(短名) | 无 |", "| BR-001(短名) / AC-1(短名) | Q-1 |")
        text = text.replace("| BR-001(短名) / FR-001(短名) | 已确定 |", "| BR-001(短名) / FR-001(短名) | [假设:Q-1] |")
        code, output = self.run_checker(text)
        self.assertEqual(code, 0, output)
        code, output = self.run_checker(text.replace("| FR-001、AC-1 |", "| 无 |"))
        self.assertEqual(code, 1, output)
        self.assertIn("第 12 章未登记该功能", output)
        self.assertIn("第 12 章未登记该验收", output)


if __name__ == "__main__":
    unittest.main()
