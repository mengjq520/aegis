import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
import upload_markdown_attachment as uploader  # noqa: E402

SAMPLE_103 = """# 详细设计说明书

- 项目名称：XBRL 信息披露平台
- 项目简称：XBRL
- 项目编号：P-XBRL-01
- 目标版本：V2026.04
- 文档版本：V1.0
- 编制人员：张三
- 编制日期：2026-12-28
"""

SAMPLE_102 = """# 概要设计说明书

- 项目简称：XBRL
"""


class UploadMarkdownAttachmentTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.md = Path(self.tmp.name) / "technical-design.md"
        self.md.write_text(SAMPLE_103, encoding="utf-8")

    def test_auto_company_filename_from_markdown_headers(self):
        name = uploader.resolve_upload_filename(
            self.md,
            SAMPLE_103,
            req_num="REQ2026108",
            summary="季报导出上报",
        )
        self.assertEqual(name, "XBRL-详细设计说明书-REQ2026108-季报导出上报.md")

    def test_explicit_product_and_doc_type_code(self):
        name = uploader.resolve_upload_filename(
            self.md,
            "# 其他标题\n",
            product="XBRL",
            doc_type="106",
            req_num="REQ-01",
            summary="架构升级",
        )
        self.assertEqual(name, "XBRL-架构设计说明书-REQ-01-架构升级.md")

    def test_summary_sanitizes_unsafe_chars(self):
        name = uploader.resolve_upload_filename(
            self.md,
            SAMPLE_102,
            req_num="REQ/2026:108",
            summary="季报 导出/上报?",
        )
        self.assertEqual(name, "XBRL-概要设计说明书-REQ2026108-季报导出上报.md")

    def test_explicit_filename_and_validation(self):
        name = uploader.resolve_upload_filename(
            self.md,
            SAMPLE_103,
            filename="XBRL-详设-REQ2026108-季报导出.md",
        )
        self.assertEqual(name, "XBRL-详设-REQ2026108-季报导出.md")

        for bad in ("../a.md", "sub/a.md", "a.docx", ".md", "a\nb.md"):
            with self.subTest(bad=bad):
                with self.assertRaises(uploader.UploadError):
                    uploader.resolve_upload_filename(self.md, SAMPLE_103, filename=bad)

    def test_conflicting_or_incomplete_flags_rejected(self):
        with self.assertRaises(uploader.UploadError):
            uploader.resolve_upload_filename(self.md, SAMPLE_103, filename="a.md", req_num="R1", summary="s")
        with self.assertRaises(uploader.UploadError):
            uploader.resolve_upload_filename(self.md, SAMPLE_103, req_num="R1")
        with self.assertRaises(uploader.UploadError):
            uploader.resolve_upload_filename(self.md, "# 详细设计说明书\n", req_num="R1", summary="功能")

    def test_default_fallback_keeps_local_filename(self):
        self.assertEqual(uploader.resolve_upload_filename(self.md, SAMPLE_103), "technical-design.md")

    def test_upload_sends_company_filename_in_multipart_body(self):
        captured = {}

        class FakeResponse(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        class FakeOpener:
            def open(self, req, timeout=30):
                captured["body"] = req.data
                payload = {
                    "code": "200",
                    "data": {
                        "id": "F-1",
                        "fileAlias": "XBRL-详细设计说明书-REQ2026108-季报导出上报.md",
                        "filePath": "/files/F-1.md",
                    },
                }
                return FakeResponse(json.dumps(payload, ensure_ascii=False).encode("utf-8"))

        env = {"HUNDSUN_UPLOAD_HEADERS_JSON": json.dumps({"devops_access_key": "dummy"})}
        with mock.patch.dict(os.environ, env, clear=False), mock.patch.object(
            uploader.urllib.request, "build_opener", return_value=FakeOpener()
        ):
            res = uploader.upload(
                self.md,
                "T202612280001",
                Path(self.tmp.name),
                req_num="REQ2026108",
                summary="季报导出上报",
            )

        self.assertEqual(res["upload_filename"], "XBRL-详细设计说明书-REQ2026108-季报导出上报.md")
        self.assertIn(
            'filename="XBRL-详细设计说明书-REQ2026108-季报导出上报.md"'.encode("utf-8"),
            captured["body"],
        )
        self.assertIn(b'name="object_type"\r\n\r\n5\r\n', captured["body"])
        self.assertEqual(res["task_number"], "T202612280001")

    def test_story_upload_sends_requirement_attachment_fields(self):
        captured = {}
        req = Path(self.tmp.name) / "requirements.md"
        req.write_text("# 需求澄清：保证金规则\n\n- 需求编号：REQ-2026-108\n", encoding="utf-8")

        class FakeResponse(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        class FakeOpener:
            def open(self, req, timeout=30):
                captured["body"] = req.data
                payload = {
                    "code": "200",
                    "data": {
                        "id": "F-2",
                        "fileAlias": "XBRL-需求规格说明书-REQ-2026-108-保证金规则.md",
                        "filePath": "/files/F-2.md",
                    },
                }
                return FakeResponse(json.dumps(payload, ensure_ascii=False).encode("utf-8"))

        env = {"HUNDSUN_UPLOAD_HEADERS_JSON": json.dumps({"devops_access_key": "dummy"})}
        with mock.patch.dict(os.environ, env, clear=False), mock.patch.object(
            uploader.urllib.request, "build_opener", return_value=FakeOpener()
        ):
            res = uploader.upload(
                req,
                "REQ-2026-108",
                Path(self.tmp.name),
                object_type="4",
                file_type="0",
                product="XBRL",
                doc_type="104",
                req_num="REQ-2026-108",
                summary="保证金规则",
            )

        self.assertEqual(res["upload_filename"], "XBRL-需求规格说明书-REQ-2026-108-保证金规则.md")
        self.assertEqual(res["object_type"], "4")
        self.assertNotIn("task_number", res)
        self.assertIn(b'name="object_type"\r\n\r\n4\r\n', captured["body"])
        self.assertIn(b'name="file_type"\r\n\r\n0\r\n', captured["body"])
        self.assertIn(b'name="number"\r\n\r\nREQ-2026-108\r\n', captured["body"])


if __name__ == "__main__":
    unittest.main()
