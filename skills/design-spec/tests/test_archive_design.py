import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
import archive_design as archiver  # noqa: E402
from test_check_design import DETAILED, fill  # noqa: E402
from test_check_design_trace import LOGIC, REQUIREMENTS  # noqa: E402

SCRIPT = Path(__file__).parents[1] / "scripts/archive_design.py"


class ArchiveDesignTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.project = Path(self.tmp.name)
        self.ev_dir = self.project / ".aegis/work/REQ-2026-108"
        self.ev_dir.mkdir(parents=True, exist_ok=True)
        self.req_path = self.ev_dir / "requirements.md"
        req_text = "# 需求澄清：季报导出上报\n- 需求编号：REQ-2026-108\n- 目标版本：XBRL6.5V202503.03.009\n\n" + REQUIREMENTS
        self.req_path.write_text(req_text, encoding="utf-8")

    def make_design(self, target_ver="XBRL6.5V202503.03.009", short_name="XBRL", refs="FR-001、BR-001、AC-1"):
        t = fill(DETAILED)
        t = t.replace("- 项目简称：测试内容", f"- 项目简称：{short_name}")
        t = t.replace("- 目标版本：测试内容", f"- 目标版本：{target_ver}")
        t = t.replace(LOGIC, LOGIC.replace("测试内容", refs))
        p = self.ev_dir / "technical-design.md"
        p.write_text(t, encoding="utf-8")
        return p

    def test_parse_version_string_variants(self):
        self.assertEqual(archiver.parse_version_string("XBRL6.5V202503.03.009"), ("XBRL6.5", "V202503.03.009"))
        self.assertEqual(archiver.parse_version_string("xbrl-report-V2026.04"), ("xbrl-report", "V2026.04"))
        self.assertEqual(archiver.parse_version_string("algomgr_V2.1.0"), ("algomgr", "V2.1.0"))
        self.assertEqual(archiver.parse_version_string("oauth-v2-V2026.04"), ("oauth-v2", "V2026.04"))
        self.assertEqual(archiver.parse_version_string("V2026.04"), (None, "V2026.04"))
        self.assertEqual(archiver.parse_version_string("2026.04"), (None, "V2026.04"))

    def test_archive_creates_standard_des_a02_path(self):
        src = self.make_design()
        proc = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--source",
                str(src),
                "--requirements",
                str(self.req_path),
                "--project-dir",
                str(self.project),
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(
            data["relative_path"],
            "docs/design/XBRL6.5/V202503.03.009/XBRL-详细设计说明书-REQ-2026-108-季报导出上报.md",
        )
        self.assertTrue((self.project / data["relative_path"]).is_file())

    def test_blocking_question_rejected_from_docs_archive(self):
        src = self.make_design()
        blocked = src.read_text(encoding="utf-8").replace(
            "| Q001 | 测试内容 | 测试内容 | 测试内容 | 测试内容 |",
            "| Q001 | 目标分支未建 | 模块1 | 架构组 | 待确认（阻塞） |",
        )
        src.write_text(blocked, encoding="utf-8")
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--source", str(src), "--requirements", str(self.req_path), "--project-dir", str(self.project)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 1)
        self.assertIn("待确认（阻塞）", proc.stderr)
        self.assertFalse((self.project / "docs/design").exists())

    def test_trace_mismatch_rejected_from_docs_archive(self):
        src = self.make_design(refs="FR-001、AC-1")  # missing BR-001
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--source", str(src), "--requirements", str(self.req_path), "--project-dir", str(self.project)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 1)
        self.assertIn("check_design_trace.py", proc.stderr)
        self.assertFalse((self.project / "docs/design").exists())


if __name__ == "__main__":
    unittest.main()
