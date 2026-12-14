import importlib
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
images = importlib.import_module("extract_story_images")
checker = importlib.import_module("check_requirements")


def task(number, html="", **extra):
    return {"task_number": number, "design_description": html, **extra}


def cli_response(rows):
    return subprocess.CompletedProcess([], 0, json.dumps(
        {"code": 0, "data": {"structuredContent": {"code": "200", "data": rows}}}), "")


class ImageRecoveryTests(unittest.TestCase):
    def test_mcp_batch_payload_scanned_without_projection(self):
        payload = {"code": "200", "data": [task("T2", '<p><img src="x"></p>'), task("T3")]}
        records = images.input_records(payload)
        self.assertEqual(set(records), {("task", "T2"), ("task", "T3")})
        self.assertEqual(images.inspect_record(records[("task", "T2")])[0][0]["field"], "design_description")

    def test_batch_matches_exact_requested_identity_and_duplicates(self):
        with patch.object(images.subprocess, "run", return_value=cli_response(
                [task("T3"), task("T2"), task("T2"), task("T999")])):
            found, missing = images.fetch_task_records(["T2", "T3", "T4"])
        self.assertEqual(set(found), {"T3"})
        self.assertEqual(missing, {"T2": "task_duplicate_identity", "T4": "task_identity_not_returned"})

    def test_cli_timeout_is_diagnostic_and_retry_is_bounded(self):
        with patch.object(images.subprocess, "run", side_effect=subprocess.TimeoutExpired("dev-cli", 30)) as run:
            history = []
            with self.assertRaisesRegex(ValueError, "task_cli_timeout"):
                images.read_task_with_retry("T2", history)
        self.assertEqual(run.call_count, 2)
        self.assertEqual(len(history), 2)

    def run_details(self, argv, root, stdin=None):
        out = StringIO()
        with patch.object(sys, "argv", ["extract_story_images.py", *argv]), \
             patch.object(sys, "stdin", StringIO(json.dumps(stdin))), \
             patch.object(images.Path, "cwd", return_value=root), \
             redirect_stdout(out):
            code = images.main()
        return code, json.loads(out.getvalue())

    def test_direct_batch_and_single_fallback_enter_same_image_scanner(self):
        root_task = task("T1", story_nums=[], design_task_numbers=["T2", "T3"])
        image_task = task("T2", '<img src="https://dev-img.hundsun.com/x">')
        responses = [cli_response([root_task]), cli_response([task("T3")]), cli_response([image_task])]
        def fake_save(items, directory):
            directory.mkdir(parents=True, exist_ok=True)
            return [{**{k: x[k] for k in ("source_kind", "source_id", "field", "position")},
                     "status": "downloaded", "file": str(directory / "image.png"),
                     "content_status": "pending_read"} for x in items]
        with tempfile.TemporaryDirectory() as tmp, \
             patch.object(images.subprocess, "run", side_effect=responses) as run, \
             patch.object(images, "save_images", side_effect=fake_save):
            root = Path(tmp)
            code, result = self.run_details(["--details", "--compact", "--task-number", "T1",
                                             "--save-dir", tmp], root)
            self.assertEqual(code, 0)
            self.assertEqual(run.call_count, 3)
            self.assertEqual(result["coverage"]["discovered_images"], 1)
            self.assertEqual(result["coverage"]["unscanned_records"], [])
            self.assertEqual(result["images"][0]["source_id"], "T2")
            self.assertTrue(Path(result["coverage_receipt"]).is_file())
            self.assertTrue(all("detail" not in x for x in result["details"]))

    def test_unscanned_is_not_zero_image_success(self):
        root_task = task("T1", story_nums=[], design_task_numbers=["T2"])
        responses = [cli_response([root_task]), cli_response([]), cli_response([])]
        with tempfile.TemporaryDirectory() as tmp, \
             patch.object(images.subprocess, "run", side_effect=responses):
            code, result = self.run_details(["--details", "--compact", "--task-number", "T1",
                                             "--save-dir", tmp], Path(tmp))
        self.assertEqual(code, 2)
        self.assertEqual(result["coverage"]["image_failures"], 0)
        self.assertEqual(result["coverage"]["unscanned_records"], [{"source_kind": "task", "source_id": "T2"}])

    def test_inventory_detects_omitted_image_and_accepts_explicit_missing(self):
        data = {"coverage": {"records": [{"source_kind": "task", "source_id": "T2", "status": "acquired"}]},
                "images": [{"source_kind": "task", "source_id": "T2", "field": "design_description",
                            "position": 1, "file": "/evidence/image.png"}]}
        doc = "## 2. 需求来源与附件核验\n"
        with tempfile.TemporaryDirectory() as tmp:
            receipt = Path(tmp) / "coverage.json"
            receipt.write_text(json.dumps(data), encoding="utf-8")
            errors, warnings = [], []
            checker.check_image_inventory(errors, warnings, doc, [receipt])
            self.assertEqual(len(errors), 1)
            marker = "[图片:task/T2/design_description/1]"
            errors, warnings = [], []
            checker.check_image_inventory(errors, warnings, doc + f"| {marker} | 视觉不可用 | 缺失 |\n", [receipt])
            self.assertEqual(errors, [])
            self.assertEqual(len(warnings), 1)
            errors, warnings = [], []
            checker.check_image_inventory(errors, warnings,
                                          doc + f"| {marker} | 原图 [原件:/evidence/image.png] | 已获取 |\n", [receipt])
            self.assertEqual((errors, warnings), ([], []))


if __name__ == "__main__":
    unittest.main()
