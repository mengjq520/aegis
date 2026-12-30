import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from test_check_design import DETAILED, OUTLINE, fill, two_modules  # noqa: E402

CHECK = Path(__file__).parents[1] / "scripts/check_design_trace.py"
REQUIREMENTS = """# 需求规格说明书

## 4.1 业务规则

| 编号 | 规则 | 出处 |
|---|---|---|
| BR-001 | 金额保留 4 位小数 | 期望-1 |

## 5. 功能需求

| 编号 | 功能 | 出处 | 优先级 |
|---|---|---|---|
| FR-001 | 导出报表 | 期望-1 | 高 |

## 11. 验收标准

| AC | 验收条件（可观测） | 对应 |
|---|---|---|
| AC-1 | 导出文件金额为 4 位小数 | BR-001 / FR-001 |
"""
LOGIC = "**对应需求与验收：**\n\n测试内容"


class CheckDesignTraceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def run_trace(self, design, requirements=REQUIREMENTS):
        d = Path(self.tmp.name) / "technical-design.md"
        r = Path(self.tmp.name) / "requirements.md"
        d.write_text(design, encoding="utf-8")
        r.write_text(requirements, encoding="utf-8")
        p = subprocess.run([sys.executable, str(CHECK), str(d), str(r)], capture_output=True, text=True)
        return p.returncode, p.stdout + p.stderr

    def detailed(self, refs, modules=1):
        t = fill(DETAILED)
        if modules == 2:
            t = two_modules(t)
        return t.replace(LOGIC, LOGIC.replace("测试内容", refs))

    def test_full_coverage_passes(self):
        rc, out = self.run_trace(self.detailed("FR-1、BR-001、AC-1"))
        self.assertEqual(rc, 0, out)

    def test_uncovered_requirement_rejected(self):
        rc, out = self.run_trace(self.detailed("FR-001、AC-1"))
        self.assertEqual(rc, 1, out)
        self.assertIn("BR-001 未被设计承接", out)

    def test_dangling_reference_rejected(self):
        rc, out = self.run_trace(self.detailed("FR-001、BR-001、AC-1、FR-009"))
        self.assertEqual(rc, 1, out)
        self.assertIn("FR-009", out)

    def test_each_module_must_reference_requirements(self):
        t = two_modules(fill(DETAILED)).replace(LOGIC, LOGIC.replace("测试内容", "FR-001、BR-001、AC-1"), 1)
        rc, out = self.run_trace(t)
        self.assertEqual(rc, 1, out)
        self.assertIn("2.2.2", out)

    def test_outline_does_not_require_module_refs(self):
        rc, out = self.run_trace(fill(OUTLINE).replace("测试内容", "FR-001、AC-1", 1))
        self.assertEqual(rc, 0, out)

    def test_requirements_without_ids(self):
        rc, _ = self.run_trace(self.detailed("FR-001"), "# 空需求\n")
        self.assertEqual(rc, 2)


if __name__ == "__main__":
    unittest.main()
