#!/usr/bin/env python3
"""L1 contract tests for git-commit skill."""

from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]


class GitCommitContractTests(unittest.TestCase):
    def read(self, relative_path: str) -> str:
        return (ROOT / relative_path).read_text(encoding="utf-8")

    def test_skill_package_has_runtime_assets(self) -> None:
        skill_dir = ROOT / "skills" / "git-commit"
        for relative in (
            "SKILL.md",
            "template/commit-template.txt",
            "script/git-commit.sh",
            "script/git-status.sh",
            "script/git-update.sh",
        ):
            self.assertTrue((skill_dir / relative).is_file(), relative)

    def test_skill_package_has_no_eval_assets(self) -> None:
        skill_dir = ROOT / "skills" / "git-commit"
        self.assertFalse((skill_dir / "eval").exists())
        self.assertFalse((skill_dir / "evals").exists())

    def test_manifest_registers_git_commit_core(self) -> None:
        manifest = json.loads(self.read("skills/install-manifest.json"))
        self.assertIn("git-commit", manifest["core"])

    def test_boundaries_documented(self) -> None:
        skill = self.read("skills/git-commit/SKILL.md")
        for marker in (
            "禁止 git commit -m",
            "禁止 --no-verify",
            "仅在用户明确要求提交时执行",
            "get_task_info",
            "[修改单编号]:",
            "mktemp",
        ):
            self.assertIn(marker, skill, marker)

    def test_maintainer_eval_layout_exists(self) -> None:
        eval_root = ROOT / "maintainer" / "eval" / "git-commit"
        for relative in (
            "offline/runner.py",
            "offline/score.py",
            "offline/dataset.json",
            "live/evals/evals.json",
            "live/run-agent-eval.sh",
        ):
            self.assertTrue((eval_root / relative).is_file(), relative)


if __name__ == "__main__":
    unittest.main()
