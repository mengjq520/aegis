#!/usr/bin/env python3
"""L1 contract tests for wiki-maintain skill."""

from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]


class WikiMaintainContractTests(unittest.TestCase):
    def read(self, relative_path: str) -> str:
        return (ROOT / relative_path).read_text(encoding="utf-8")

    def test_skill_package_has_runtime_assets(self) -> None:
        skill_dir = ROOT / "skills" / "wiki-maintain"
        self.assertTrue((skill_dir / "SKILL.md").is_file())
        self.assertTrue((skill_dir / "references/pattern-template.md").is_file())

    def test_skill_package_has_no_eval_assets(self) -> None:
        skill_dir = ROOT / "skills" / "wiki-maintain"
        self.assertFalse((skill_dir / "eval").exists())
        self.assertFalse((skill_dir / "evals").exists())

    def test_manifest_registers_wiki_maintain_optional(self) -> None:
        manifest = json.loads(self.read("skills/install-manifest.json"))
        self.assertIn("wiki-maintain", manifest["optional"])

    def test_boundaries_documented(self) -> None:
        skill = self.read("skills/wiki-maintain/SKILL.md")
        for marker in (
            "不修改业务代码",
            "不修改 Skill 正文",
            "不把 Wiki 注入执行上下文",
            "不覆盖已有 pattern 页全文",
            "MISSING_RUN_RECORD",
            "NOISE_ONLY",
            "add-capability",
        ):
            self.assertIn(marker, skill, marker)

    def test_maintainer_eval_layout_exists(self) -> None:
        eval_root = ROOT / "maintainer" / "eval" / "wiki-maintain"
        for relative in (
            "offline/runner.py",
            "offline/score.py",
            "offline/dataset.json",
            "pilot/dataset.json",
            "live/evals/evals.json",
            "live/run-agent-eval.sh",
        ):
            self.assertTrue((eval_root / relative).is_file(), relative)


if __name__ == "__main__":
    unittest.main()
