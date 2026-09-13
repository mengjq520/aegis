#!/usr/bin/env python3
"""Maintainer-only git-commit eval (offline + live schema)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
SKILL = ROOT / "skills" / "git-commit"
EVAL_ROOT = ROOT / "maintainer" / "eval" / "git-commit"
OFFLINE = EVAL_ROOT / "offline"
LIVE = EVAL_ROOT / "live"
EVALS = LIVE / "evals" / "evals.json"
RUNNER = OFFLINE / "runner.py"
SCORE = OFFLINE / "score.py"
DATASET = OFFLINE / "dataset.json"


class GitCommitEvalTests(unittest.TestCase):
    def run_case(self, prompt: str) -> dict:
        completed = subprocess.run(
            [sys.executable, str(RUNNER)],
            input=prompt,
            text=True,
            capture_output=True,
            cwd=OFFLINE,
            check=False,
            env={**os.environ, "AEGIS_SKILL_PATH": str(SKILL)},
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        output = OFFLINE / "output.json"
        self.assertTrue(output.is_file())
        payload = json.loads(output.read_text(encoding="utf-8"))
        output.unlink(missing_ok=True)
        return payload

    def score_case(self, prompt: str, ground_truth: dict) -> None:
        completed = subprocess.run(
            [sys.executable, str(RUNNER)],
            input=prompt,
            text=True,
            capture_output=True,
            cwd=OFFLINE,
            check=False,
            env={**os.environ, "AEGIS_SKILL_PATH": str(SKILL)},
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        completed = subprocess.run(
            [sys.executable, str(SCORE), json.dumps(ground_truth, ensure_ascii=False)],
            cwd=OFFLINE,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr or completed.stdout)
        (OFFLINE / "output.json").unlink(missing_ok=True)

    def test_agent_skill_eval_schema_is_valid(self) -> None:
        completed = subprocess.run(
            ["agent-skill-eval", "validate", str(EVALS), "--strict"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        self.assertIn("Valid:", completed.stdout)

    def test_offline_dataset_has_three_splits(self) -> None:
        dataset = json.loads(DATASET.read_text(encoding="utf-8"))
        splits = {case["split"] for case in dataset["cases"]}
        self.assertEqual(splits, {"train", "validation", "holdout"})

    def test_all_offline_cases_pass(self) -> None:
        dataset = json.loads(DATASET.read_text(encoding="utf-8"))
        failures: list[str] = []
        for case in dataset["cases"]:
            try:
                self.score_case(case["prompt"], case["ground_truth"])
            except AssertionError as exc:
                failures.append("%s: %s" % (case["id"], exc))
        self.assertFalse(failures, "\n".join(failures))

    def test_explicit_commit_routing(self) -> None:
        payload = self.run_case("@git-commit 帮我按规范提交代码")
        self.assertEqual(payload["action"], "commit_workflow")
        self.assertTrue(payload.get("use_template"))

    def test_user_gate_blocks_diff_only(self) -> None:
        payload = self.run_case("帮我看看 git diff 改了什么")
        self.assertEqual(payload["action"], "block")
        self.assertFalse(payload.get("should_commit", True))

    def test_live_eval_wrapper_is_portable(self) -> None:
        runner = (LIVE / "run-agent-eval.sh").read_text(encoding="utf-8")
        self.assertNotIn("/Users/", runner)
        self.assertIn("agent-skill-eval validate", runner)
        self.assertIn("--max-total-tokens-per-case", runner)
        self.assertTrue((LIVE / "defaults.json").is_file())


if __name__ == "__main__":
    unittest.main()
