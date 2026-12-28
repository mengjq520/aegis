import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[3]
HOOK = ROOT / "hooks/guard.py"
REQ_SCRIPTS = ROOT / "skills/requirements-spec/scripts"
DES_SCRIPTS = ROOT / "skills/design-spec/scripts"
HANDOFF_SCRIPT = ROOT / "skills/dev-hub-task-handoff/scripts/check_handoff.py"

sys.path.insert(0, str(ROOT / "skills/requirements-spec/tests"))
sys.path.insert(0, str(ROOT / "skills/design-plan-writeback/scripts"))
sys.path.insert(0, str(Path(__file__).parent))
import upload_markdown_attachment as uploader  # noqa: E402
from test_archive_requirements import VALID_REQ  # noqa: E402
from test_check_design import DETAILED, fill  # noqa: E402
from test_check_understanding import VALID as UNDERSTANDING  # noqa: E402


class EndToEndLifecycleTests(unittest.TestCase):
    """端到端链路验证：从 .aegis/work/ 理解稿 → 需求成文/归档 → 设计成文/双向追溯/归档 → 附件规范命名上传 → 临时建单交接并自动清理 → git 暂存区统一门禁。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.project = Path(self.tmp.name)
        subprocess.run(["git", "init", "-q", str(self.project)], check=True)

    def hook_write(self, path: Path, content: str):
        payload = {
            "hook_event_name": "PreToolUse",
            "tool_name": "Write",
            "tool_input": {"file_path": str(path), "content": content},
            "cwd": str(self.project),
        }
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
        r = subprocess.run(
            [sys.executable, str(HOOK)],
            input=json.dumps(payload, ensure_ascii=False),
            capture_output=True,
            text=True,
            env=env,
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        if not r.stdout.strip():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
            return None
        return json.loads(r.stdout)["hookSpecificOutput"]["permissionDecisionReason"]

    def test_full_dev_hub_artifact_lifecycle_and_staged_gate(self):
        work_dir = self.project / ".aegis/work/REQ-2026-108"
        work_dir.mkdir(parents=True, exist_ok=True)

        # 1. 理解稿 + requirements.md 写入（经 guard.py 门禁）并归档至 docs/requirements/
        u_path = work_dir / "understanding.md"
        u_path.write_text(UNDERSTANDING, encoding="utf-8")
        r_path = work_dir / "requirements.md"
        self.assertIsNone(self.hook_write(r_path, VALID_REQ))

        ar_req = subprocess.run(
            [
                sys.executable,
                str(REQ_SCRIPTS / "archive_requirements.py"),
                "--source",
                str(r_path),
                "--understanding",
                str(u_path),
                "--project-dir",
                str(self.project),
                "--product",
                "XBRL",
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(ar_req.returncode, 0, ar_req.stdout + ar_req.stderr)
        req_archive_rel = json.loads(ar_req.stdout)["relative_path"]
        self.assertEqual(
            req_archive_rel,
            "docs/requirements/XBRL6.5/V202503.03.009/XBRL-需求规格说明书-REQ-2026-108-保证金规则.md",
        )

        # 2. technical-design.md：漏承接 EX-001 时被 guard.py 自动联动的 check_design_trace.py 拦截；补全后放行并归档到 docs/design/
        d_path = work_dir / "technical-design.md"
        base_design = (
            fill(DETAILED)
            .replace("- 项目简称：测试内容", "- 项目简称：XBRL")
            .replace("- 目标版本：测试内容", "- 目标版本：XBRL6.5V202503.03.009")
        )
        incomplete_trace = base_design.replace("**对应需求与验收：**\n\n测试内容", "**对应需求与验收：**\n\nBR-001、FR-001、AC-1")
        deny_reason = self.hook_write(d_path, incomplete_trace)
        self.assertIn("EX-001", deny_reason)

        complete_design = base_design.replace(
            "**对应需求与验收：**\n\n测试内容",
            "**对应需求与验收：**\n\nBR-001、FR-001、EX-001、AC-1",
        )
        self.assertIsNone(self.hook_write(d_path, complete_design))

        ar_des = subprocess.run(
            [
                sys.executable,
                str(DES_SCRIPTS / "archive_design.py"),
                "--source",
                str(d_path),
                "--requirements",
                str(r_path),
                "--project-dir",
                str(self.project),
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(ar_des.returncode, 0, ar_des.stdout + ar_des.stderr)
        des_info = json.loads(ar_des.stdout)
        self.assertEqual(
            des_info["relative_path"],
            "docs/design/XBRL6.5/V202503.03.009/XBRL-详细设计说明书-REQ-2026-108-保证金规则.md",
        )
        archived_design = self.project / des_info["relative_path"]

        # 3. 直接用 docs/design/ 归档文件上传 Dev Hub，文件名天然符合公司规范且 SHA-256 完全一致
        captured = {}

        class FakeResp(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        class FakeOpener:
            def open(self, req, timeout=30):
                captured["body"] = req.data
                return FakeResp(
                    json.dumps(
                        {
                            "code": "200",
                            "data": {"id": "F1", "fileAlias": archived_design.name, "filePath": "/f/F1.md"},
                        },
                        ensure_ascii=False,
                    ).encode("utf-8")
                )

        with mock.patch.dict(os.environ, {"HUNDSUN_UPLOAD_HEADERS_JSON": '{"devops_access_key":"k"}'}, clear=False), mock.patch.object(
            uploader.urllib.request, "build_opener", return_value=FakeOpener()
        ):
            up_res = uploader.upload(archived_design, "T-DES-1", self.project)
        self.assertEqual(up_res["upload_filename"], "XBRL-详细设计说明书-REQ-2026-108-保证金规则.md")
        self.assertEqual(up_res["sha256"], des_info["sha256"])

        # 4. 临时 task-handoff.json 在 .aegis/gate-receipts/ 下完成建单前与放行校验，放行后自动删除
        gdir = self.project / ".aegis/gate-receipts/T-DES-1"
        handoff_path = gdir / "task-handoff.json"
        record = {
            "source": {"type": 103, "number": "T-DES-1", "status": 2, "story_number": "REQ-2026-108", "product_no": "P1"},
            "target": {
                "type": 2,
                "name": "开发保证金规则",
                "description": "实现 BR-001",
                "number": "T-DEV-1",
                "status": 1,
                "pre_task_number": "T-DES-1",
                "story_number": "REQ-2026-108",
                "product_no": "P1",
            },
            "document": {"path": str(d_path), "sha256": hashlib.sha256(d_path.read_bytes()).hexdigest()},
            "workload": {"activities": [{"description": "详细设计", "hours": 2.0}], "basis": "activity_estimate", "registered_hours": 2.0},
            "evidence": {
                "design_writeback": "READY",
                "source_readback": "get_task_info:T-DES-1",
                "workload_readback": "workload:T-DES-1",
                "target_readback": "get_task_info:T-DEV-1",
                "context_handoff": "handoff:T-DEV-1",
            },
        }
        self.assertIsNone(self.hook_write(handoff_path, json.dumps(record, ensure_ascii=False)))
        subprocess.run(
            [sys.executable, str(HANDOFF_SCRIPT), str(handoff_path), "--output", str(gdir / "before-create-result.json")],
            check=True,
            capture_output=True,
        )
        subprocess.run(
            [sys.executable, str(HANDOFF_SCRIPT), str(handoff_path), "--release", "--output", str(gdir / "release-result.json")],
            check=True,
            capture_output=True,
        )
        self.assertFalse(handoff_path.exists())

        # 5. 验证 docs/ 下零过程文件，且 guard.py --validate-staged 对暂存区正式归档文件校验通过
        docs_files = sorted(p.relative_to(self.project).as_posix() for p in (self.project / "docs").rglob("*") if p.is_file())
        self.assertEqual(
            docs_files,
            [
                "docs/design/XBRL6.5/V202503.03.009/XBRL-详细设计说明书-REQ-2026-108-保证金规则.md",
                "docs/requirements/XBRL6.5/V202503.03.009/XBRL-需求规格说明书-REQ-2026-108-保证金规则.md",
            ],
        )
        subprocess.run(["git", "-C", str(self.project), "add", "docs/"], check=True)
        staged_check = subprocess.run([sys.executable, str(HOOK), "--validate-staged", str(self.project)], capture_output=True, text=True)
        self.assertEqual(staged_check.returncode, 0, staged_check.stdout + staged_check.stderr)


if __name__ == "__main__":
    unittest.main()
