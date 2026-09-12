#!/usr/bin/env python3
"""Maintainer-only dev-workitem eval (offline + live schema)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
SKILL = ROOT / "skills" / "dev-workitem"
EVAL_ROOT = ROOT / "maintainer" / "eval" / "dev-workitem"
OFFLINE = EVAL_ROOT / "offline"
LIVE = EVAL_ROOT / "live"
EVALS = LIVE / "evals" / "evals.json"
RUNNER = OFFLINE / "runner.py"
SCORE = OFFLINE / "score.py"
DATASET = OFFLINE / "dataset.json"


class DevWorkitemEvalTests(unittest.TestCase):
    def run_case(self, prompt: str) -> dict:
        completed = subprocess.run(
            [sys.executable, str(RUNNER)],
            input=prompt,
            text=True,
            capture_output=True,
            cwd=OFFLINE,
            check=False,
            env={
                **os.environ,
                "AEGIS_SKILL_PATH": str(SKILL),
            },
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

    def test_skill_package_has_no_eval_assets(self) -> None:
        skill_dir = SKILL
        self.assertFalse((skill_dir / "eval").exists())
        self.assertFalse((skill_dir / "evals").exists())

    def test_agent_skill_eval_schema_is_valid(self) -> None:
        completed = subprocess.run(
            [
                "agent-skill-eval",
                "validate",
                str(EVALS),
                "--strict",
            ],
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

    def test_inbox_case_routing(self) -> None:
        payload = self.run_case("我的待办")
        self.assertEqual(payload["mode"], "inbox")
        self.assertEqual(payload["first_read"], "references/inbox.md")

    def test_detail_only_number(self) -> None:
        payload = self.run_case("T202609100877")
        self.assertEqual(payload["mode"], "detail")
        self.assertFalse(payload.get("allows_write", True))

    def test_live_eval_wrapper_is_portable(self) -> None:
        wrapper = (LIVE / "bin" / "claude").read_text(encoding="utf-8")
        runner = (LIVE / "run-agent-eval.sh").read_text(encoding="utf-8")
        for text in (wrapper, runner):
            self.assertNotIn("/Users/", text)
            self.assertNotRegex(text, r"mengjq|/home/[^/\s]+")
        self.assertIn("CLAUDE_BIN", wrapper)
        self.assertIn("AEGIS_EVAL_CLAUDE_PROFILE", wrapper)
        self.assertIn("AEGIS_EVAL_KEYCHAIN_SERVICE", wrapper)
        self.assertIn("AEGIS_EVAL_HARNESS_BASE_URL", runner)
        self.assertIn("claude-code=deepseek-flash", runner)
        self.assertIn("agent-skill-eval validate", runner)
        self.assertIn("agent-skill-eval doctor", runner)
        self.assertIn("--max-total-tokens-per-case", runner)
        self.assertIn("--max-cost-per-case", runner)
        self.assertIn("--budget-action", runner)
        self.assertIn("smoke", runner)
        self.assertTrue((LIVE / "agent-env.example.sh").is_file())
        self.assertTrue((LIVE / "defaults.json").is_file())

    def test_live_evals_do_not_force_skill_invocation(self) -> None:
        payload = json.loads(EVALS.read_text(encoding="utf-8"))
        forced = [
            case["id"]
            for case in payload["evals"]
            if case.get("force_skill_invocation")
        ]
        self.assertEqual(forced, [], "remove force_skill_invocation after trigger proven")

    def test_live_defaults_smoke_ids_exist(self) -> None:
        defaults = json.loads((LIVE / "defaults.json").read_text(encoding="utf-8"))
        eval_ids = {case["id"] for case in json.loads(EVALS.read_text(encoding="utf-8"))["evals"]}
        for smoke_id in defaults["smoke_eval_ids"]:
            self.assertIn(smoke_id, eval_ids)

    def test_run_live_changed_script_exists(self) -> None:
        script = ROOT / "maintainer" / "eval" / "run-live-changed.sh"
        self.assertTrue(script.is_file())
        text = script.read_text(encoding="utf-8")
        self.assertIn("git diff", text)
        self.assertIn("dev-workitem", text)


if __name__ == "__main__":
    unittest.main()
