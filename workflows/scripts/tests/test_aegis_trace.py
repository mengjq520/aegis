#!/usr/bin/env python3

import json
import os
import tempfile
import unittest
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from aegis_trace import (
    append_event,
    append_from_hook_payload,
    init_evolution,
    init_iteration,
    record_case_outcome,
    resolve_active_task_id,
    resolve_evolution_context,
)


class AegisTraceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.runs_dir = Path(self.tempdir.name)
        for key in (
            "AEGIS_TASK_ID",
            "AEGIS_EVOLUTION_ID",
            "AEGIS_ITERATION",
            "AEGIS_CASE_ID",
        ):
            os.environ.pop(key, None)

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def _write_record(self, name: str, body: str) -> None:
        (self.runs_dir / name).write_text(body, encoding="utf-8")

    def test_resolve_single_record(self) -> None:
        self._write_record("T-001.md", "| 任务状态 | EXECUTING |\n")
        self.assertEqual(resolve_active_task_id(self.runs_dir), "T-001")

    def test_resolve_in_progress_when_multiple(self) -> None:
        self._write_record(
            "T-old.md",
            "| 任务状态 | COMPLETED |\n| 当前阶段 | done |\n",
        )
        self._write_record("T-active.md", "| 任务状态 | EXECUTING |\n")
        self.assertEqual(resolve_active_task_id(self.runs_dir), "T-active")

    def test_append_tool_event_is_append_only(self) -> None:
        self._write_record("T-001.md", "| 任务状态 | EXECUTING |\n")
        first = append_event(
            self.runs_dir,
            event="tool_use",
            tool_name="Read",
            tool_input={"file_path": "/tmp/demo.txt"},
            tool_response={"content": "hello"},
        )
        second = append_event(
            self.runs_dir,
            event="tool_use",
            tool_name="Bash",
            tool_input={"command": "echo ok"},
            tool_response="ok\n",
        )
        self.assertIsNotNone(first)
        self.assertIsNotNone(second)
        trace_file = self.runs_dir / "raw" / "T-001" / "trace.jsonl"
        lines = trace_file.read_text(encoding="utf-8").strip().splitlines()
        self.assertEqual(len(lines), 2)
        first_payload = json.loads(lines[0])
        second_payload = json.loads(lines[1])
        self.assertEqual(first_payload["seq"], 1)
        self.assertEqual(second_payload["seq"], 2)
        self.assertTrue((self.runs_dir / "raw" / "T-001" / "manifest.json").is_file())

    def test_redacts_secrets(self) -> None:
        self._write_record("T-001.md", "| 任务状态 | EXECUTING |\n")
        append_event(
            self.runs_dir,
            event="tool_use",
            tool_name="Bash",
            tool_input={"command": "export API_KEY=sk-abcdefghijklmnopqrstuvwxyz"},
            tool_response="done",
        )
        trace_file = self.runs_dir / "raw" / "T-001" / "trace.jsonl"
        payload = json.loads(trace_file.read_text(encoding="utf-8").strip())
        dumped = json.dumps(payload)
        self.assertNotIn("sk-abcdefghijklmnopqrstuvwxyz", dumped)
        self.assertIn("<redacted>", dumped)

    def test_append_user_prompt_from_hook(self) -> None:
        self._write_record("T-001.md", "| 任务状态 | EXECUTING |\n")
        append_from_hook_payload(
            self.runs_dir,
            {"hook_event_name": "UserPromptSubmit", "prompt": "fix login bug"},
        )
        trace_file = self.runs_dir / "raw" / "T-001" / "trace.jsonl"
        payload = json.loads(trace_file.read_text(encoding="utf-8").strip())
        self.assertEqual(payload["event"], "user_prompt")
        self.assertEqual(payload["prompt"], "fix login bug")

    def test_claude_code_post_tool_payload(self) -> None:
        self._write_record("T-001.md", "| 任务状态 | EXECUTING |\n")
        append_from_hook_payload(
            self.runs_dir,
            {
                "hook_event_name": "PostToolUse",
                "tool_name": "Read",
                "tool_input": {"file_path": "/tmp/demo.txt"},
                "tool_result": {"content": "hello"},
            },
        )
        trace_file = self.runs_dir / "raw" / "T-001" / "trace.jsonl"
        payload = json.loads(trace_file.read_text(encoding="utf-8").strip())
        self.assertEqual(payload["tool_name"], "Read")
        self.assertEqual(payload["tool_response"], {"content": "hello"})

    def test_claude_code_user_prompt_payload(self) -> None:
        self._write_record("T-001.md", "| 任务状态 | EXECUTING |\n")
        append_from_hook_payload(
            self.runs_dir,
            {"hook_event_name": "UserPromptSubmit", "user_prompt": "fix login bug"},
        )
        trace_file = self.runs_dir / "raw" / "T-001" / "trace.jsonl"
        payload = json.loads(trace_file.read_text(encoding="utf-8").strip())
        self.assertEqual(payload["prompt"], "fix login bug")

    def test_evolution_context_routes_before_task(self) -> None:
        self._write_record("T-001.md", "| 任务状态 | EXECUTING |\n")
        init_evolution(
            self.runs_dir,
            evolution_id="proposal-001",
            target="demo-skill",
            dataset_id="demo-dataset",
        )
        init_iteration(
            self.runs_dir,
            evolution_id="proposal-001",
            iteration=1,
            split="train",
            skill_version="baseline",
            cases=["learn-001"],
        )
        os.environ["AEGIS_EVOLUTION_ID"] = "proposal-001"
        os.environ["AEGIS_ITERATION"] = "1"
        os.environ["AEGIS_CASE_ID"] = "learn-001"

        append_event(
            self.runs_dir,
            event="tool_use",
            tool_name="Read",
            tool_input={"file_path": "/tmp/demo.txt"},
            tool_response={"content": "hello"},
        )

        trace_file = (
            self.runs_dir
            / "raw"
            / "evolutions"
            / "proposal-001"
            / "iter-001"
            / "cases"
            / "learn-001"
            / "trace.jsonl"
        )
        self.assertTrue(trace_file.is_file())
        payload = json.loads(trace_file.read_text(encoding="utf-8").strip())
        self.assertEqual(payload["case_id"], "learn-001")
        self.assertEqual(payload["iteration"], "001")
        self.assertFalse((self.runs_dir / "raw" / "T-001" / "trace.jsonl").exists())
        self.assertEqual(resolve_evolution_context(), ("proposal-001", "001", "learn-001"))

    def test_iteration_init_is_immutable(self) -> None:
        init_evolution(
            self.runs_dir,
            evolution_id="proposal-001",
            target="demo-skill",
            dataset_id="demo-dataset",
        )
        init_iteration(
            self.runs_dir,
            evolution_id="proposal-001",
            iteration=1,
            split="train",
            skill_version="baseline",
            cases=["learn-001"],
        )
        with self.assertRaises(ValueError):
            init_iteration(
                self.runs_dir,
                evolution_id="proposal-001",
                iteration=1,
                split="train",
                skill_version="baseline",
                cases=["learn-002"],
            )

    def test_case_outcome_is_immutable(self) -> None:
        init_evolution(
            self.runs_dir,
            evolution_id="proposal-001",
            target="demo-skill",
            dataset_id="demo-dataset",
        )
        init_iteration(
            self.runs_dir,
            evolution_id="proposal-001",
            iteration=1,
            split="train",
            skill_version="baseline",
            cases=["learn-001"],
        )
        record_case_outcome(
            self.runs_dir,
            evolution_id="proposal-001",
            iteration=1,
            case_id="learn-001",
            success=True,
        )
        with self.assertRaises(ValueError):
            record_case_outcome(
                self.runs_dir,
                evolution_id="proposal-001",
                iteration=1,
                case_id="learn-001",
                success=False,
            )


if __name__ == "__main__":
    unittest.main()
