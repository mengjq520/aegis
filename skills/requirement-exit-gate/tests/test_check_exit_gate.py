import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = Path(__file__).resolve().parents[1] / "scripts/check_exit_gate.py"
sys.path.insert(0, str(ROOT / "skills/requirements-spec/tests"))
from test_archive_requirements import VALID_REQ  # noqa: E402
from test_check_understanding import VALID as UNDERSTANDING  # noqa: E402

READY_UNDERSTANDING = UNDERSTANDING.replace("- 结论：默认采用 不计入 [源:需求单 description 只列合约保证金与权利金]", "- 结论：已确认 不计入 [源:需求单 description 只列合约保证金与权利金]")
READY_REQ = (
    VALID_REQ.replace("| Q-1 | 文案 | 不影响计算 | 默认采用 | 原始需求 |", "| Q-1 | 文案 | 不影响计算 | 已确认 | 原始需求 |")
    .replace("不涉及：仅需求分析节点", "| 类型 | 理由 | 备选 |\n|---|---|---|\n| 103 | 模块内算法与表字段调整 | 102 |")
)
CONFIRM_REQ = VALID_REQ.replace("不涉及：仅需求分析节点", "| 类型 | 理由 | 备选 |\n|---|---|---|\n| 103 | 模块内算法与表字段调整 | 102 |")


class CheckExitGateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.project = Path(self.tmp.name)
        self.work = self.project / ".aegis/work/REQ-2026-108"
        self.work.mkdir(parents=True)
        self.req = self.work / "requirements.md"
        self.und = self.work / "understanding.md"

    def write_pair(self, req_text, und_text):
        self.req.write_text(req_text, encoding="utf-8")
        self.und.write_text(und_text, encoding="utf-8")

    def archive(self, text):
        dest = self.project / "docs/requirements/XBRL/V202503.03.009/XBRL-需求规格说明书-REQ-2026-108-保证金规则.md"
        dest.parent.mkdir(parents=True)
        dest.write_text(text, encoding="utf-8")
        return dest

    def run_gate(self, *extra):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--project-dir", str(self.project), "--req-num", "REQ-2026-108", *extra],
            capture_output=True,
            text=True,
        )

    def load(self, proc):
        return json.loads(proc.stdout)

    def test_missing_requirements_is_blocked(self):
        proc = self.run_gate()
        payload = self.load(proc)
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(payload["outcome"], "BLOCKED")
        self.assertIn("REQUIREMENTS_MISSING", payload["errors"])

    def test_ready_when_validators_archive_and_baseline_match(self):
        self.write_pair(READY_REQ, READY_UNDERSTANDING)
        self.archive(READY_REQ)
        proc = self.run_gate("--baseline-version", "XBRL6.5V202503.03.009")
        payload = self.load(proc)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(payload["outcome"], "READY")
        self.assertEqual(payload["errors"], [])
        self.assertTrue(payload["archive_path"])

    def test_default_adopted_is_confirm(self):
        self.write_pair(CONFIRM_REQ, UNDERSTANDING)
        self.archive(CONFIRM_REQ)
        proc = self.run_gate("--baseline-version", "XBRL6.5V202503.03.009")
        payload = self.load(proc)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(payload["outcome"], "CONFIRM")
        self.assertTrue(any(item.startswith("DEFAULT_ADOPTED ") for item in payload["warnings"]))

    def test_section_13_placeholder_fails_exit_gate(self):
        self.write_pair(VALID_REQ, UNDERSTANDING)
        self.archive(VALID_REQ)
        proc = self.run_gate()
        payload = self.load(proc)
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(payload["outcome"], "BLOCKED")
        self.assertIn("CHECK_REQUIREMENTS_EXIT_GATE_FAILED", payload["errors"])

    def test_archive_sha_mismatch_is_blocked(self):
        self.write_pair(READY_REQ, READY_UNDERSTANDING)
        self.archive(READY_REQ + "\n")
        proc = self.run_gate()
        payload = self.load(proc)
        self.assertEqual(payload["outcome"], "BLOCKED")
        self.assertIn("ARCHIVE_SHA_MISMATCH", payload["errors"])

    def test_baseline_mismatch_is_blocked(self):
        self.write_pair(READY_REQ, READY_UNDERSTANDING)
        self.archive(READY_REQ)
        proc = self.run_gate("--baseline-version", "OTHER")
        payload = self.load(proc)
        self.assertEqual(payload["outcome"], "BLOCKED")
        self.assertIn("BASELINE_VERSION_MISMATCH", payload["errors"])


if __name__ == "__main__":
    unittest.main()
