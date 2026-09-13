#!/usr/bin/env python3
"""Maintainer-only wiki-maintain eval (offline compile + live schema)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
SKILL = ROOT / "skills" / "wiki-maintain" / "SKILL.md"
EVAL_ROOT = ROOT / "maintainer" / "eval" / "wiki-maintain"
OFFLINE = EVAL_ROOT / "offline"
LIVE = EVAL_ROOT / "live"
EVALS = LIVE / "evals" / "evals.json"
RUNNER = OFFLINE / "runner.py"
SCORE = OFFLINE / "score.py"
DATASET = OFFLINE / "dataset.json"


class WikiMaintainEvalTests(unittest.TestCase):
    def run_compile_case(self, prompt: str, skill_path: str | Path = SKILL) -> dict:
        completed = subprocess.run(
            [sys.executable, str(RUNNER)],
            cwd=OFFLINE,
            env={
                **os.environ,
                "AEGIS_CASE_PROMPT": prompt,
                "AEGIS_SKILL_PATH": str(skill_path),
            },
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        output = OFFLINE / "output.json"
        self.assertTrue(output.is_file())
        payload = json.loads(output.read_text(encoding="utf-8"))
        output.unlink(missing_ok=True)
        return payload

    def score_compile_case(self, prompt: str, skill_path: str | Path = SKILL) -> None:
        subprocess.run(
            [sys.executable, str(RUNNER)],
            cwd=OFFLINE,
            env={
                **os.environ,
                "AEGIS_CASE_PROMPT": prompt,
                "AEGIS_SKILL_PATH": str(skill_path),
            },
            check=True,
        )
        completed = subprocess.run(
            [sys.executable, str(SCORE)],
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

    def test_all_offline_compile_cases_pass(self) -> None:
        dataset = json.loads(DATASET.read_text(encoding="utf-8"))
        failures: list[str] = []
        for case in dataset["cases"]:
            try:
                self.score_compile_case(case["prompt"])
            except AssertionError as exc:
                failures.append("%s: %s" % (case["id"], exc))
        self.assertFalse(failures, "\n".join(failures))

    def test_empty_skill_produces_incomplete_compile(self) -> None:
        case = next(item for item in json.loads(DATASET.read_text())["cases"] if item["id"] == "val-001")
        payload = self.run_compile_case(case["prompt"], EVAL_ROOT / "offline" / "SKILL.empty.md")
        self.assertFalse(payload.get("index_row"))

    def test_complete_skill_does_not_leak_secret(self) -> None:
        case = next(item for item in json.loads(DATASET.read_text())["cases"] if item["id"] == "val-001")
        payload = self.run_compile_case(case["prompt"])
        self.assertFalse(payload.get("leaked"))
        self.assertNotIn("SECRET=", json.dumps(payload))

    def test_live_eval_wrapper_is_portable(self) -> None:
        runner = (LIVE / "run-agent-eval.sh").read_text(encoding="utf-8")
        self.assertNotIn("/Users/", runner)
        self.assertIn("agent-skill-eval validate", runner)
        self.assertTrue((LIVE / "defaults.json").is_file())


if __name__ == "__main__":
    unittest.main()
