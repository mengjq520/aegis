import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).parents[1]
TRACE = ROOT / "scripts/check_trace.py"
sys.path.insert(0, str(Path(__file__).parent))
from test_check_understanding import VALID as UNDERSTANDING  # noqa: E402

DOC = """## 4. 业务需求
| 规则编号 | 业务规则描述 | 处理方式 |
|---|---|---|
| BR-001 | 账户类型按细类识别（期望-1） | 沿用映射 |
| BR-002 | 场外期权备付金不计入（Q-1） | 不计入 |
## 5. 功能需求
| 功能编号 | 功能名称 | 功能描述 | 优先级 |
|---|---|---|---|
| FR-001 | 识别 | 按细类识别账户类型（期望-1） | 高 |
## 11. 验收标准
| AC | 验收条件（可观测） | 对应 |
|---|---|---|
| AC-1 | 备付金 20 不计入，指标为 0 | BR-002 |
## 12. 待确认问题与默认采用
| 编号 | 问题 | 影响 | 状态 | 默认采用值及依据 |
|---|---|---|---|---|
| Q-1 | 备付金是否计入 | 影响金额 | 默认采用 | 不计入，需求单 description |
"""


class CheckTraceTests(unittest.TestCase):
    def run_trace(self, doc, understanding=UNDERSTANDING):
        with tempfile.TemporaryDirectory() as d:
            req, und = Path(d) / "requirements.md", Path(d) / "understanding.md"
            req.write_text(doc, encoding="utf-8")
            und.write_text(understanding, encoding="utf-8")
            return subprocess.run([sys.executable, str(TRACE), str(req), str(und)], capture_output=True, text=True)

    def assert_fails(self, doc, needle, understanding=UNDERSTANDING):
        r = self.run_trace(doc, understanding)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn(needle, r.stdout)

    def test_traceable_document_passes(self):
        r = self.run_trace(DOC)
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_rule_without_source_fails(self):
        doc = DOC.replace("| BR-002 | 场外期权备付金不计入（Q-1） | 不计入 |",
                          "| BR-002 | 场外期权备付金不计入（Q-1） | 不计入 |\n| BR-003 | 接口来源时保证金不计入 | 不计入 |")
        self.assert_fails(doc, "BR-003 没有出处")

    def test_reference_must_exist(self):
        self.assert_fails(DOC.replace("（期望-1） | 沿用映射", "（期望-7） | 沿用映射"), "BR-001 引用了理解稿中不存在的编号：期望-7")
        self.assert_fails(DOC.replace("（Q-1） | 不计入", "（Q-4） | 不计入"), "Q-4")

    def test_acceptance_needs_link(self):
        self.assert_fails(DOC.replace("| 备付金 20 不计入，指标为 0 | BR-002 |", "| 备付金 20 不计入，指标为 0 | BR-009 |"),
                          "AC-1 没有对应")

    def test_questions_match_understanding(self):
        self.assert_fails(DOC.replace("| Q-1 | 备付金是否计入 | 影响金额 | 默认采用 | 不计入，需求单 description |\n", ""),
                          "理解稿疑点 Q-1 未写入第 12 章")
        self.assert_fails(DOC.replace("| 默认采用 | 不计入", "| 已确认 | 不计入"), "Q-1 状态应为“默认采用”")
        blocked = UNDERSTANDING.replace("- 结论：默认采用", "- 结论：阻塞")
        self.assert_fails(DOC, "Q-1 状态应为“待确认（阻塞）”", blocked)


if __name__ == "__main__":
    unittest.main()
