import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from test_check_understanding import VALID as UNDERSTANDING  # noqa: E402

SCRIPT = Path(__file__).parents[1] / "scripts/archive_requirements.py"

VALID_REQ = """# 需求澄清：保证金规则
- 需求编号：REQ-2026-108
- 目标版本：XBRL6.5V202503.03.009
- 客户：通用
- 更新时间：2026-12-14

## 1. 背景与目标
核验保证金规则。
## 2. 需求来源与附件核验
原始需求与确认记录。
## 3. 范围与非目标
仅保证金。
## 4. 业务需求
| 规则编号 | 业务规则描述 | 处理方式 |
|---|---|---|
| BR-001 | 保证金（期望-1） | 按比例计算 |
## 5. 功能需求
| 功能编号 | 功能名称 | 功能描述 | 优先级 |
|---|---|---|---|
| FR-001 | 计算 | 保证金计算（期望-1） | 高 |
## 6. 数据需求
不涉及：无新增数据契约。
## 7. 接口需求
不涉及：无新增接口。
## 8. 非功能需求
不涉及：无新增非功能要求。
## 9. 异常及边界场景
| 编号 | 异常场景 | 预期处理方式 |
|---|---|---|
| EX-001 | 无持仓 | 不计算（Q-1） |
## 10. 现状与证据
代码快照基线：不涉及：仅业务分析
| 结论 | 证据 |
|---|---|
| 目标口径 | 原始需求 |
## 11. 验收标准
| AC | 验收条件（可观测） | 对应 |
|---|---|---|
| AC-1 | 保证金100乘50%为50 | BR-001 / FR-001 |
## 12. 待确认问题与默认采用
| 编号 | 问题 | 影响 | 状态 | 默认采用值及依据 |
|---|---|---|---|---|
| Q-1 | 文案 | 不影响计算 | 默认采用 | 原始需求 |
## 13. 设计类型建议
不涉及：仅需求分析节点
"""


class ArchiveRequirementsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.project = Path(self.tmp.name)
        self.ev_dir = self.project / ".aegis/work/REQ-2026-108"
        self.ev_dir.mkdir(parents=True, exist_ok=True)
        self.u_path = self.ev_dir / "understanding.md"
        self.u_path.write_text(UNDERSTANDING, encoding="utf-8")
        self.r_path = self.ev_dir / "requirements.md"
        self.r_path.write_text(VALID_REQ, encoding="utf-8")

    def test_archive_creates_standard_requirements_path(self):
        proc = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--source",
                str(self.r_path),
                "--understanding",
                str(self.u_path),
                "--project-dir",
                str(self.project),
                "--product",
                "XBRL",
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(
            data["relative_path"],
            "docs/requirements/XBRL6.5/V202503.03.009/XBRL-需求规格说明书-REQ-2026-108-保证金规则.md",
        )
        self.assertTrue((self.project / data["relative_path"]).is_file())

    def test_blocking_question_rejected_from_docs_archive(self):
        blocked_u = UNDERSTANDING.replace("- 结论：默认采用 原始需求", "- 结论：阻塞 待业务确认")
        blocked_r = VALID_REQ.replace("| Q-1 | 文案 | 不影响计算 | 默认采用 | 原始需求 |", "| Q-1 | 文案 | 影响范围 | 待确认（阻塞） | — |")
        self.u_path.write_text(blocked_u, encoding="utf-8")
        self.r_path.write_text(blocked_r, encoding="utf-8")
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--source", str(self.r_path), "--understanding", str(self.u_path), "--project-dir", str(self.project), "--product", "XBRL"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 1)
        self.assertIn("待确认（阻塞）", proc.stderr)
        self.assertFalse((self.project / "docs/requirements").exists())

    def test_exit_gate_checks_g0_rules_and_reports_default_adopted(self):
        check_req = Path(__file__).parents[1] / "scripts/check_requirements.py"
        exit_ready = VALID_REQ.replace("不涉及：仅需求分析节点", "| 类型 | 理由 | 备选 |\n|---|---|---|\n| 103 | 模块内算法与表字段调整 | 102 |")

        def run_exit(content):
            self.r_path.write_text(content, encoding="utf-8")
            p = subprocess.run([sys.executable, str(check_req), "--exit-gate", str(self.r_path)], capture_output=True, text=True)
            return p.returncode, p.stdout + p.stderr

        # 1. Valid exit-gate document passes and surfaces DEFAULT_ADOPTED Q-1
        rc, out = run_exit(exit_ready)
        self.assertEqual(rc, 0, out)
        self.assertIn("DEFAULT_ADOPTED Q-1", out)

        # 2. Section 13 cannot be 不涉及 under --exit-gate
        rc, out = run_exit(VALID_REQ)
        self.assertEqual(rc, 1)
        self.assertIn("章节 13 须明确选定下游设计类型", out)

        # 3. Uncovered FR rejected (G0-B1/B5)
        uncovered = exit_ready.replace("| FR-001 | 计算 | 保证金计算（期望-1） | 高 |",
                                       "| FR-001 | 计算 | 保证金计算（期望-1） | 高 |\n| FR-002 | 导出 | 导出报表（期望-1） | 中 |")
        rc, out = run_exit(uncovered)
        self.assertEqual(rc, 1)
        self.assertIn("FR-002 未被章节 11 任何验收标准（AC）覆盖", out)

        # 4. Vague wording rejected (G0-B5)
        vague = exit_ready.replace("保证金100乘50%为50", "保证金计算结果满足业务需求")
        rc, out = run_exit(vague)
        self.assertEqual(rc, 1)
        self.assertIn("满足业务需求", out)

        # 5. Unquantified performance NFR rejected (G0-B4), quantified passes
        unquant_nfr = exit_ready.replace("不涉及：无新增非功能要求。", "性能要求：高并发场景下接口响应迅速。")
        rc, out = run_exit(unquant_nfr)
        self.assertEqual(rc, 1)
        self.assertIn("G0-B4", out)
        quant_nfr = exit_ready.replace("不涉及：无新增非功能要求。", "性能要求：20 并发下接口 P95 响应耗时 <= 500ms。")
        self.assertEqual(run_exit(quant_nfr)[0], 0)

        # 6. Financial calculation without precision/rounding cue rejected (G0-B3)
        no_prec = exit_ready.replace("按比例计算", "做汇率折算")
        rc, out = run_exit(no_prec)
        self.assertEqual(rc, 1)
        self.assertIn("G0-B3", out)
        with_prec = exit_ready.replace("按比例计算", "做汇率折算并保留 4 位小数四舍五入")
        self.assertEqual(run_exit(with_prec)[0], 0)


if __name__ == "__main__":
    unittest.main()
