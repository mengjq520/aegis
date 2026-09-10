#!/usr/bin/env python3

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from aegis_evolution_rollout import (
    export_eval_records,
    load_dataset,
    next_pending_case,
    sync_iteration,
    verify_and_record,
)
from aegis_trace import append_event, record_case_outcome


class AegisEvolutionRolloutTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tempdir.name)
        self.runs_dir = self.root / "runs"
        self.runs_dir.mkdir()
        self.dataset_path = self.root / "dataset.json"
        self.dataset_path.write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "dataset_id": "demo",
                    "dataset_version": "v1",
                    "target": "demo-skill",
                    "cases": [
                        {
                            "id": "learn-001",
                            "split": "train",
                            "prompt": "do case one",
                            "ground_truth": "ok",
                            "verify": {"command": "echo ok", "cwd": "."},
                        },
                        {
                            "id": "learn-002",
                            "split": "train",
                            "prompt": "do case two",
                            "ground_truth": "ok",
                            "verify": {"command": "echo ok", "cwd": "."},
                        },
                    ],
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_sync_writes_inputs(self) -> None:
        sync_iteration(
            self.runs_dir,
            self.dataset_path,
            evolution_id="proposal-001",
            iteration=1,
            split="train",
            skill_version="baseline",
        )
        case_input = self.runs_dir / "raw/evolutions/proposal-001/iter-001/cases/learn-001/input.json"
        self.assertTrue(case_input.is_file())
        payload = json.loads(case_input.read_text(encoding="utf-8"))
        self.assertEqual(payload["prompt"], "do case one")

    def test_verify_and_record(self) -> None:
        sync_iteration(
            self.runs_dir,
            self.dataset_path,
            evolution_id="proposal-001",
            iteration=1,
            split="train",
            skill_version="baseline",
        )
        outcome = verify_and_record(
            self.runs_dir,
            self.root,
            evolution_id="proposal-001",
            iteration=1,
            case_id="learn-001",
        )
        self.assertTrue(outcome.is_file())
        payload = json.loads(outcome.read_text(encoding="utf-8"))
        self.assertTrue(payload["success"])

    def test_next_pending_case(self) -> None:
        sync_iteration(
            self.runs_dir,
            self.dataset_path,
            evolution_id="proposal-001",
            iteration=1,
            split="train",
            skill_version="baseline",
        )
        pending = next_pending_case(self.runs_dir, "proposal-001", 1)
        self.assertIsNotNone(pending)
        assert pending is not None
        self.assertEqual(pending["case_id"], "learn-001")
        verify_and_record(
            self.runs_dir,
            self.root,
            evolution_id="proposal-001",
            iteration=1,
            case_id="learn-001",
        )
        pending = next_pending_case(self.runs_dir, "proposal-001", 1)
        self.assertEqual(pending["case_id"], "learn-002")

    def test_export_eval_records(self) -> None:
        sync_iteration(
            self.runs_dir,
            self.dataset_path,
            evolution_id="proposal-001",
            iteration=1,
            split="train",
            skill_version="baseline", model="test-model", environment="test-env", budget="test-budget",
        )
        os.environ["AEGIS_EVOLUTION_ID"] = "proposal-001"
        os.environ["AEGIS_ITERATION"] = "1"
        os.environ["AEGIS_CASE_ID"] = "learn-001"
        append_event(
            self.runs_dir,
            event="tool_use",
            tool_name="Bash",
            tool_input={"command": "echo ok"},
            tool_response="ok\n",
        )
        record_case_outcome(
            self.runs_dir,
            evolution_id="proposal-001",
            iteration=1,
            case_id="learn-001",
            success=True,
        )
        verify_and_record(
            self.runs_dir,
            self.root,
            evolution_id="proposal-001",
            iteration=1,
            case_id="learn-002",
        )
        payload = export_eval_records(
            self.runs_dir,
            evolution_id="proposal-001",
            iteration=1,
            dataset_path=self.dataset_path,
            target="demo-skill",
            skill_version="baseline",
            model="test-model",
            environment="test-env",
            budget="test-budget",
            split="train",
        )
        self.assertEqual(len(payload["records"]), 2)
        self.assertTrue(payload["records"][0]["success"])

    def test_cli_sync_and_status(self) -> None:
        script = Path(__file__).resolve().parents[1] / "aegis_evolution_rollout.py"
        sync = subprocess.run(
            [
                sys.executable,
                str(script),
                "sync",
                "--runs-dir",
                str(self.runs_dir),
                "--dataset",
                str(self.dataset_path),
                "--evolution-id",
                "proposal-001",
                "--iteration",
                "1",
                "--split",
                "train",
                "--skill-version",
                "baseline",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(sync.returncode, 0, sync.stderr)
        status = subprocess.run(
            [
                sys.executable,
                str(script),
                "status",
                "--runs-dir",
                str(self.runs_dir),
                "--evolution-id",
                "proposal-001",
                "--iteration",
                "1",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(status.returncode, 0, status.stderr)
        payload = json.loads(status.stdout)
        self.assertEqual(len(payload), 2)

    def test_load_dataset_rejects_duplicate_ids(self) -> None:
        bad = self.root / "bad.json"
        bad.write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "dataset_id": "demo",
                    "target": "demo-skill",
                    "cases": [
                        {"id": "x", "split": "train", "prompt": "a"},
                        {"id": "x", "split": "train", "prompt": "b"},
                    ],
                }
            ),
            encoding="utf-8",
        )
        with self.assertRaises(ValueError):
            load_dataset(bad)


if __name__ == "__main__":
    unittest.main()
