import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).parents[1]
CHECK = ROOT / "scripts/check_understanding.py"
RENDER = ROOT / "scripts/render_skeleton.py"
sys.path.insert(0, str(ROOT / "scripts"))
from check_requirements import SECTIONS  # noqa: E402

DOUBT = """### Q-1 场外期权备付金是否计入场外期权保证金和权利金
- 候选：计入，按账户类型归场外期权
- 候选：不计入，该指标只取合约级保证金与权利金
- 区分输入：底层仅有场外期权备付金 20、合约保证金 0 时指标取值
- 反证（子代理）：按原件复核，未找到计入依据，反例为科目行备付金由市值类指标取数
- 证据：computing-engine-index/.../OtcOptionMarginAmountBase.java:88@8d8ba9791
- 结论：默认采用 不计入 [源:需求单 description 只列合约保证金与权利金]
"""

VALID = f"""# 需求理解稿

## 目标

外部标的的备付金、保证金按账户类型区分，四个分子指标穿透时取对应类别。

## 业务期望

1. 账户类型由科目行虚拟证券细类识别 [源:需求单 design_note 第 1 张图片]
2. 场外期权备付金不计入场外期权保证金和权利金 [推断] 见 Q-1

## 现状

- 保证金类型条件按细类映射 1-9。

## 疑点

{DOUBT}"""


class CheckUnderstandingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def write(self, text):
        p = self.dir / "understanding.md"
        p.write_text(text, encoding="utf-8")
        return p

    def run_script(self, script, *args):
        return subprocess.run([sys.executable, str(script), *map(str, args)], capture_output=True, text=True)

    def assert_fails(self, text, needle):
        r = self.run_script(CHECK, self.write(text))
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn(needle, r.stdout)

    def test_valid_understanding_passes(self):
        r = self.run_script(CHECK, self.write(VALID))
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("疑点 1 个，阻塞 0 个", r.stdout)

    def test_unsourced_expectation_fails(self):
        self.assert_fails(VALID.replace(" [源:需求单 design_note 第 1 张图片]", ""), "业务期望缺来源")

    def test_inference_must_point_to_existing_doubt(self):
        self.assert_fails(VALID.replace("[推断] 见 Q-1", "[推断]"), "业务期望缺来源")
        self.assert_fails(VALID.replace("[推断] 见 Q-1", "[推断] 见 Q-9"), "不存在的疑点 Q-9")

    def test_doubt_requires_counterevidence(self):
        text = "\n".join(l for l in VALID.splitlines() if not l.startswith("- 反证"))
        self.assert_fails(text, "Q-1 缺少 反证")

    def test_doubt_requires_two_candidates(self):
        text = VALID.replace("- 候选：计入，按账户类型归场外期权\n", "")
        self.assert_fails(text, "Q-1 候选解释少于两条")

    def test_evidence_needs_locator(self):
        text = VALID.replace("computing-engine-index/.../OtcOptionMarginAmountBase.java:88@8d8ba9791", "代码里有体现")
        self.assert_fails(text, "Q-1 证据没有可回读的定位")

    def test_design_conclusions_are_clues_not_evidence(self):
        text = VALID.replace("computing-engine-index/.../OtcOptionMarginAmountBase.java:88@8d8ba9791",
                             "T202612112585 design_description 第 3 节")
        self.assert_fails(text, "Q-1 证据只引用设计结论或派生内容")
        mixed = VALID.replace("computing-engine-index/.../OtcOptionMarginAmountBase.java:88@8d8ba9791",
                              "design_description 第 3 节；OtcOptionMarginAmountBase.java:88@8d8ba9791")
        self.assertEqual(self.run_script(CHECK, self.write(mixed)).returncode, 0)
        self.assert_fails(VALID.replace("[源:需求单 design_note 第 1 张图片]", "[源:technical-design.md V1.9]"),
                          "业务期望只以设计结论或派生内容为来源")

    def test_placeholders_do_not_pass(self):
        text = VALID.replace("- 反证（子代理）：按原件复核，未找到计入依据，反例为科目行备付金由市值类指标取数",
                             "- 反证（子代理）：待补")
        self.assert_fails(text, "Q-1 反证 仍是占位内容（待补）")
        self.assert_fails(VALID.replace("- 区分输入：", "- 区分输入：TBD "), "Q-1 区分输入 仍是占位内容")
        self.assert_fails(VALID.replace("1. 账户类型", "1. TODO 账户类型"), "业务期望仍是占位内容")
        self.assert_fails(VALID.replace("- 区分输入：", "- 区分输入：待补充 "), "Q-1 区分输入 仍是占位内容")

    def test_ordinary_wording_is_not_a_placeholder(self):
        text = VALID.replace("- 候选：计入，按账户类型归场外期权", "- 候选：缺少评审意见原文，阻塞等待补充")
        self.assertEqual(self.run_script(CHECK, self.write(text)).returncode, 0)

    def test_default_needs_basis(self):
        text = VALID.replace(" [源:需求单 description 只列合约保证金与权利金]", "，倾向现状")
        self.assert_fails(text, "Q-1 默认采用缺依据")
        same = VALID.replace(" [源:需求单 description 只列合约保证金与权利金]", "，两种候选解释结果相同")
        self.assertEqual(self.run_script(CHECK, self.write(same)).returncode, 0)

    def test_derived_outputs_are_clues_not_sources(self):
        derived = "[源:任务 T202612130005 description「场外期权备付金是否计入按 Q-1 默认不计入」]"
        self.assert_fails(VALID.replace("[源:需求单 design_note 第 1 张图片]", derived), "业务期望只以设计结论或派生内容为来源")
        self.assert_fails(VALID.replace("[源:需求单 description 只列合约保证金与权利金]", derived), "Q-1 结论依据只引用设计结论或派生内容")
        evidence = VALID.replace("computing-engine-index/.../OtcOptionMarginAmountBase.java:88@8d8ba9791", "设计任务 CHG-001 改动点")
        self.assert_fails(evidence, "Q-1 证据只引用设计结论或派生内容")
        mixed = VALID.replace("computing-engine-index/.../OtcOptionMarginAmountBase.java:88@8d8ba9791",
                              "OtcOptionMarginAmountBase.java:88@8d8ba9791，同 Q-1 口径")
        self.assertEqual(self.run_script(CHECK, self.write(mixed)).returncode, 0)

    def test_ruling_must_be_known(self):
        self.assert_fails(VALID.replace("- 结论：默认采用", "- 结论：倾向"), "Q-1 结论须以")

    def test_missing_heading_fails(self):
        self.assert_fails(VALID.replace("## 目标", "## 背景"), "缺少二级标题 ## 目标")

    def test_no_doubt_needs_basis(self):
        base = VALID.replace(" [推断] 见 Q-1", " [源:需求单 description]").split("## 疑点")[0] + "## 疑点\n\n"
        self.assert_fails(base, "无疑点")
        r = self.run_script(CHECK, self.write(base + "无疑点：需求原文与评审记录口径一致\n"))
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_skeleton_withheld_until_understanding_passes(self):
        out = self.dir / "requirements.md"
        bad = self.write(VALID.replace(" [源:需求单 design_note 第 1 张图片]", ""))
        r = self.run_script(RENDER, bad, out)
        self.assertEqual(r.returncode, 1)
        self.assertIn("UNDERSTANDING_MISSING", r.stdout)
        self.assertFalse(out.exists())

    def test_skeleton_matches_requirements_contract(self):
        out = self.dir / "requirements.md"
        r = self.run_script(RENDER, self.write(VALID), out)
        self.assertEqual(r.returncode, 0, r.stdout)
        skeleton = out.read_text(encoding="utf-8")
        for number, title in SECTIONS:
            self.assertIn(f"## {number}. {title}", skeleton)


if __name__ == "__main__":
    unittest.main()
