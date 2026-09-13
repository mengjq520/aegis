#!/usr/bin/env python3

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "workflows" / "scripts"))

from aegis_verify_exec import (  # noqa: E402
    append_verify_exec_row,
    discover_plan,
    gate,
    has_fresh_verify_exec,
    is_business_path,
    staged_digest,
)


class AegisVerifyExecTests(unittest.TestCase):
    def test_is_business_path(self) -> None:
        self.assertTrue(is_business_path("src/main/java/Foo.java"))
        self.assertFalse(is_business_path("hooks/pre-tool.sh"))
        self.assertFalse(is_business_path(".claude/skills/foo/SKILL.md"))

    def test_discover_plan_from_pom(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            (root / "pom.xml").write_text("<project></project>", encoding="utf-8")
            steps = discover_plan(root, "standard")
            labels = [label for label, _ in steps]
            self.assertIn("compile", labels)
            self.assertIn("unit-test", labels)

    def test_discover_plan_integration(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            (root / "pom.xml").write_text(
                "<project><build><plugins><artifact>maven-failsafe-plugin</artifact></plugins></build></project>",
                encoding="utf-8",
            )
            steps = discover_plan(root, "integration")
            labels = [label for label, _ in steps]
            self.assertIn("integration-test", labels)

    def test_gate_skips_without_business_staged_files(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.email", "a@b.c"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.name", "test"], cwd=root, check=True)
            record = root / "run.md"
            record.write_text(
                "## 验证记录\n| 命令/方式 | 结果 | 说明 |\n| --- | --- | --- |\n",
                encoding="utf-8",
            )
            code, msg = gate(record, root)
            self.assertEqual(code, 0)
            self.assertIn("skipped", msg)

    def test_gate_runs_script_and_appends_row(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.email", "a@b.c"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.name", "test"], cwd=root, check=True)
            script = root / "verify.sh"
            script.write_text("#!/bin/sh\necho ok\n", encoding="utf-8")
            script.chmod(0o755)
            (root / "pom.xml").write_text("<project></project>", encoding="utf-8")
            java = root / "src/main/java/Foo.java"
            java.parent.mkdir(parents=True)
            java.write_text("class Foo {}\n", encoding="utf-8")
            subprocess.run(["git", "add", "src/main/java/Foo.java"], cwd=root, check=True)
            record = root / "run.md"
            record.write_text(
                "## 变更契约\n| 验证 Profile | standard |\n## 验证记录\n| 命令/方式 | 结果 | 说明 |\n| --- | --- | --- |\n",
                encoding="utf-8",
            )
            os.environ["AEGIS_MVN"] = str(script)
            try:
                code, _msg = gate(record, root)
            finally:
                del os.environ["AEGIS_MVN"]
            self.assertEqual(code, 0)
            text = record.read_text(encoding="utf-8")
            self.assertIn("[verify-exec]", text)

    def test_has_fresh_verify_exec(self) -> None:
        digest = staged_digest(["src/main/java/Foo.java"])
        text = f"## 验证记录\n| ./verify.sh | pass | [verify-exec] digest={digest} step=unit-test exit=0 |\n"
        self.assertTrue(has_fresh_verify_exec(text, digest))

    def test_append_verify_exec_row_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            record = Path(raw) / "run.md"
            record.write_text(
                "## 验证记录\n| 命令/方式 | 结果 | 说明 |\n| --- | --- | --- |\n",
                encoding="utf-8",
            )
            digest = staged_digest(["a.java"])
            append_verify_exec_row(record, digest, "unit-test", ["mvn", "test"], 0, "ok")
            first = record.read_text(encoding="utf-8")
            append_verify_exec_row(record, digest, "unit-test", ["mvn", "test"], 0, "ok")
            second = record.read_text(encoding="utf-8")
            self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
