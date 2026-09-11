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
    diagnose_capture,
    healthcheck_capture,
    init_evolution,
    init_iteration,
    process_hook_payload,
    record_case_outcome,
    resolve_active_task_id,
    resolve_evolution_context,
    sync_transcript_delta,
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


    def test_resolve_active_task_pin(self) -> None:
        self._write_record(
            "T-old.md",
            "| 任务状态 | COMPLETED |\n| 当前阶段 | done |\n",
        )
        self._write_record(
            "T-new.md",
            "| 任务状态 | COMPLETED |\n| 当前阶段 | done |\n",
        )
        (self.runs_dir / ".active-task").write_text("T-new\n", encoding="utf-8")
        self.assertEqual(resolve_active_task_id(self.runs_dir), "T-new")

    def test_resolve_active_task_from_archive(self) -> None:
        archive = self.runs_dir / "archive"
        archive.mkdir()
        (archive / "T-done.md").write_text(
            "| 任务状态 | COMPLETED |\n| 当前阶段 | done |\n",
            encoding="utf-8",
        )
        (self.runs_dir / ".active-task").write_text("T-done\n", encoding="utf-8")
        self.assertEqual(resolve_active_task_id(self.runs_dir), "T-done")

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

    def test_sync_transcript_delta(self) -> None:
        self._write_record("T-001.md", "| 任务状态 | EXECUTING |\n")
        transcript = self.runs_dir / "session.jsonl"
        transcript.write_text(
            "\n".join(
                [
                    json.dumps({"type": "user", "message": {"role": "user", "content": "hello"}}),
                    json.dumps(
                        {
                            "type": "assistant",
                            "message": {
                                "role": "assistant",
                                "content": [{"type": "text", "text": "world"}],
                            },
                        }
                    ),
                ]
            )
            + "\n",
            encoding="utf-8",
        )
        sync_transcript_delta(self.runs_dir, str(transcript))
        trace_file = self.runs_dir / "raw" / "T-001" / "trace.jsonl"
        lines = trace_file.read_text(encoding="utf-8").strip().splitlines()
        self.assertEqual(len(lines), 2)
        first = json.loads(lines[0])
        second = json.loads(lines[1])
        self.assertEqual(first["event"], "transcript_user")
        self.assertEqual(second["event"], "transcript_assistant")

    def test_process_hook_payload_includes_transcript(self) -> None:
        self._write_record("T-001.md", "| 任务状态 | EXECUTING |\n")
        transcript = self.runs_dir / "session.jsonl"
        transcript.write_text(
            json.dumps({"type": "assistant", "message": {"role": "assistant", "content": "done"}}) + "\n",
            encoding="utf-8",
        )
        process_hook_payload(
            self.runs_dir,
            {
                "hook_event_name": "PostToolUse",
                "tool_name": "Read",
                "tool_input": {},
                "tool_result": "ok",
                "transcript_path": str(transcript),
            },
        )
        trace_file = self.runs_dir / "raw" / "T-001" / "trace.jsonl"
        self.assertGreaterEqual(len(trace_file.read_text(encoding="utf-8").strip().splitlines()), 2)

    def test_healthcheck_reports_missing_route(self) -> None:
        report = healthcheck_capture(self.runs_dir, self.runs_dir)
        self.assertIn("未绑定", report)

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

    def test_sync_keeps_partial_line_until_complete(self) -> None:
        self._write_record("T-001.md", "| 任务状态 | EXECUTING |\n")
        transcript = self.runs_dir / "session.jsonl"
        first = json.dumps({"type": "user", "message": {"role": "user", "content": "hello"}}, ensure_ascii=False)
        transcript.write_bytes((first + "\n{\"type\":\"user\",\"message\":{\"role\":\"user\",\"content\":\"hel").encode("utf-8"))
        sync_transcript_delta(self.runs_dir, str(transcript))
        trace_file = self.runs_dir / "raw" / "T-001" / "trace.jsonl"
        lines = [json.loads(line) for line in trace_file.read_text(encoding="utf-8").splitlines() if line.strip()]
        events = [item["event"] for item in lines if item.get("event") != "trace_diagnostic"]
        self.assertEqual(events, ["transcript_user"])
        self.assertEqual(lines[0]["text"], "hello")

        with transcript.open("ab") as handle:
            handle.write(b"lo\"}}\n")
        sync_transcript_delta(self.runs_dir, str(transcript))
        lines = [json.loads(line) for line in trace_file.read_text(encoding="utf-8").splitlines() if line.strip()]
        events = [item["event"] for item in lines if item.get("event") != "trace_diagnostic"]
        self.assertEqual(events, ["transcript_user", "transcript_user"])
        self.assertEqual(lines[-1]["text"], "hello")

    def test_sync_utf8_split_across_chunks(self) -> None:
        self._write_record("T-001.md", "| 任务状态 | EXECUTING |\n")
        transcript = self.runs_dir / "session.jsonl"
        payload = json.dumps(
            {"type": "user", "message": {"role": "user", "content": "你好世界"}},
            ensure_ascii=False,
        ) + "\n"
        encoded = payload.encode("utf-8")
        transcript.write_bytes(encoded[: encoded.rfind("世界".encode("utf-8")) + 1])
        sync_transcript_delta(self.runs_dir, str(transcript))
        trace_file = self.runs_dir / "raw" / "T-001" / "trace.jsonl"
        if trace_file.is_file():
            events = [
                json.loads(line)
                for line in trace_file.read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
            self.assertFalse(any(item.get("event") == "transcript_user" for item in events))
        with transcript.open("ab") as handle:
            handle.write(encoded[encoded.rfind("世界".encode("utf-8")) + 1 :])
        sync_transcript_delta(self.runs_dir, str(transcript))
        lines = [json.loads(line) for line in trace_file.read_text(encoding="utf-8").splitlines() if line.strip()]
        user_events = [item for item in lines if item.get("event") == "transcript_user"]
        self.assertEqual(len(user_events), 1)
        self.assertEqual(user_events[0]["text"], "你好世界")

    def test_corrupt_line_emits_visible_diagnostic(self) -> None:
        self._write_record("T-001.md", "| 任务状态 | EXECUTING |\n")
        transcript = self.runs_dir / "session.jsonl"
        good = json.dumps({"type": "user", "message": {"role": "user", "content": "ok"}})
        transcript.write_text(good + "\n{not-json\n", encoding="utf-8")
        sync_transcript_delta(self.runs_dir, str(transcript))
        trace_file = self.runs_dir / "raw" / "T-001" / "trace.jsonl"
        lines = [json.loads(line) for line in trace_file.read_text(encoding="utf-8").splitlines() if line.strip()]
        self.assertTrue(any(item.get("event") == "transcript_user" for item in lines))
        diagnostics = [item for item in lines if item.get("event") == "trace_diagnostic"]
        self.assertTrue(diagnostics)
        self.assertIn("json", json.dumps(diagnostics[0], ensure_ascii=False).lower())

    def test_duplicate_source_event_is_not_replayed(self) -> None:
        self._write_record("T-001.md", "| 任务状态 | EXECUTING |\n")
        event = {
            "hook_event_name": "UserPromptSubmit",
            "prompt": "same prompt",
            "session_id": "sess-1",
            "uuid": "evt-dup-1",
        }
        append_from_hook_payload(self.runs_dir, event)
        append_from_hook_payload(self.runs_dir, event)
        trace_file = self.runs_dir / "raw" / "T-001" / "trace.jsonl"
        lines = [json.loads(line) for line in trace_file.read_text(encoding="utf-8").splitlines() if line.strip()]
        prompts = [item for item in lines if item.get("event") == "user_prompt"]
        self.assertEqual(len(prompts), 1)

    def test_ambiguous_tasks_do_not_write(self) -> None:
        self._write_record("T-001.md", "| 任务状态 | EXECUTING |\n")
        self._write_record("T-002.md", "| 任务状态 | EXECUTING |\n")
        result = append_event(self.runs_dir, event="user_prompt", prompt="should not land")
        self.assertIsNone(result)
        self.assertFalse((self.runs_dir / "raw" / "T-001" / "trace.jsonl").exists())
        self.assertFalse((self.runs_dir / "raw" / "T-002" / "trace.jsonl").exists())

    def test_missing_explicit_task_does_not_guess(self) -> None:
        self._write_record("T-001.md", "| 任务状态 | EXECUTING |\n")
        os.environ["AEGIS_TASK_ID"] = "T-missing"
        self.assertIsNone(resolve_active_task_id(self.runs_dir))
        result = append_from_hook_payload(
            self.runs_dir,
            {"hook_event_name": "UserPromptSubmit", "prompt": "no guess"},
        )
        self.assertIsNone(result)
        self.assertFalse((self.runs_dir / "raw" / "T-001" / "trace.jsonl").exists())

    def test_concurrent_appends_have_unique_seq(self) -> None:
        self._write_record("T-001.md", "| 任务状态 | EXECUTING |\n")
        from concurrent.futures import ThreadPoolExecutor

        def _write(index: int) -> None:
            append_event(self.runs_dir, event="user_prompt", prompt="p-%d" % index)

        with ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(_write, range(20)))
        trace_file = self.runs_dir / "raw" / "T-001" / "trace.jsonl"
        lines = [json.loads(line) for line in trace_file.read_text(encoding="utf-8").splitlines() if line.strip()]
        seqs = [item["seq"] for item in lines]
        self.assertEqual(len(seqs), 20)
        self.assertEqual(len(set(seqs)), 20)
        self.assertEqual(sorted(seqs), list(range(1, 21)))

    def test_healthcheck_not_ok_when_required_hook_missing(self) -> None:
        repo = self.runs_dir / "repo"
        hooks = repo / "hooks"
        hooks.mkdir(parents=True)
        (hooks / "post-tool-trace-capture.sh").write_text("#!/bin/bash\n", encoding="utf-8")
        (hooks / "user-prompt-trace-capture.sh").write_text("#!/bin/bash\n", encoding="utf-8")
        settings = {
            "hooks": {
                "UserPromptSubmit": [
                    {"hooks": [{"type": "command", "command": "bash user-prompt-trace-capture.sh"}]}
                ],
                "PostToolUse": [
                    {"hooks": [{"type": "command", "command": "bash post-tool-trace-capture.sh"}]}
                ],
            }
        }
        (repo / "settings.json").write_text(json.dumps(settings), encoding="utf-8")
        report = diagnose_capture(self.runs_dir, repo)
        self.assertIn(report.get("overall"), {"partial", "not_installed", "stale"})
        self.assertFalse(report.get("ok"))
        text = healthcheck_capture(self.runs_dir, repo)
        self.assertNotRegex(text, r"trace hooks: 已安装")
        self.assertIn("Stop", json.dumps(report, ensure_ascii=False))

    def test_healthcheck_not_ok_when_required_hook_not_executable(self) -> None:
        repo = self.runs_dir / "repo-noexec"
        hooks = repo / "hooks"
        hooks.mkdir(parents=True)
        settings = {"hooks": {}}
        for event, script in (
            ("UserPromptSubmit", "user-prompt-trace-capture"),
            ("PostToolUse", "post-tool-trace-capture"),
            ("Stop", "stop-transcript-capture"),
        ):
            path = hooks / ("%s.sh" % script)
            path.write_text("#!/bin/bash\n", encoding="utf-8")
            path.chmod(0o644)
            settings["hooks"][event] = [
                {"hooks": [{"type": "command", "command": "bash %s.sh" % script}]}
            ]
        (repo / "settings.json").write_text(json.dumps(settings), encoding="utf-8")
        report = diagnose_capture(self.runs_dir, repo)
        self.assertFalse(report.get("ok"))
        self.assertEqual(report.get("overall"), "partial")
        self.assertFalse(report["required_hooks"]["UserPromptSubmit"]["executable"])
        text = healthcheck_capture(self.runs_dir, repo)
        self.assertIn("不可执行", text)

    def test_source_capture_hooks_are_executable(self) -> None:
        root = Path(__file__).resolve().parents[3]
        for name in (
            "user-prompt-trace-capture.sh",
            "post-tool-trace-capture.sh",
            "stop-transcript-capture.sh",
        ):
            path = root / "hooks" / name
            self.assertTrue(path.is_file(), path)
            self.assertTrue(os.access(path, os.X_OK), "%s must be executable" % path)

    def test_diagnose_settings_hook_order_is_not_stale(self) -> None:
        repo = self.runs_dir / "repo-order"
        src_hooks = {
            "UserPromptSubmit": [
                {"hooks": [{"type": "command", "command": "bash user-prompt-trace-capture.sh"}]}
            ],
            "PostToolUse": [
                {"matcher": ".*", "hooks": [{"type": "command", "command": "bash post-tool-trace-capture.sh"}]},
                {"matcher": "Bash", "hooks": [{"type": "command", "command": "bash other.sh"}]},
            ],
            "Stop": [
                {"hooks": [{"type": "command", "command": "bash stop-transcript-capture.sh"}]}
            ],
        }
        dest_hooks = {
            "UserPromptSubmit": src_hooks["UserPromptSubmit"],
            "PostToolUse": list(reversed(src_hooks["PostToolUse"])),
            "Stop": src_hooks["Stop"],
        }
        for rel_hooks, rel_settings, rel_trace in (
            ("hooks", "settings.json", "workflows/scripts/aegis_trace.py"),
            (".claude/hooks", ".claude/settings.json", ".claude/workflows/scripts/aegis_trace.py"),
        ):
            (repo / rel_hooks).mkdir(parents=True, exist_ok=True)
            (repo / Path(rel_trace).parent).mkdir(parents=True, exist_ok=True)
            for name in (
                "user-prompt-trace-capture.sh",
                "post-tool-trace-capture.sh",
                "stop-transcript-capture.sh",
            ):
                path = repo / rel_hooks / name
                path.write_text("#!/bin/bash\n", encoding="utf-8")
                path.chmod(0o755)
            (repo / rel_trace).write_text("print('trace')\n", encoding="utf-8")
        (repo / "settings.json").write_text(json.dumps({"hooks": src_hooks}), encoding="utf-8")
        (repo / ".claude" / "settings.json").write_text(
            json.dumps({"hooks": dest_hooks}, indent=4),
            encoding="utf-8",
        )
        report = diagnose_capture(self.runs_dir, repo)
        self.assertNotEqual(report["deploy_fingerprints"]["settings.json"]["source"], report["deploy_fingerprints"]["settings.json"]["deployed"])
        self.assertNotEqual(report.get("deploy_state"), "stale")
        self.assertNotEqual(report.get("overall"), "stale")

    def test_settings_sync_preserves_permissions(self) -> None:
        from aegis_trace import apply_settings_sync, settings_sync_plan

        src = self.runs_dir / "src-settings.json"
        dest = self.runs_dir / "dest-settings.json"
        src.write_text(
            json.dumps(
                {
                    "permissions": {"allow": ["Bash(from-source)"]},
                    "hooks": {
                        "Stop": [
                            {"hooks": [{"type": "command", "command": "bash stop-transcript-capture.sh"}]}
                        ]
                    },
                }
            ),
            encoding="utf-8",
        )
        dest.write_text(
            json.dumps(
                {
                    "permissions": {"allow": ["Bash(local-only)"], "defaultMode": "bypassPermissions"},
                    "statusLine": {"type": "command", "command": "bash local-status"},
                    "hooks": {
                        "SessionStart": [
                            {"hooks": [{"type": "command", "command": "bash local-session.sh"}]}
                        ]
                    },
                }
            ),
            encoding="utf-8",
        )
        plan = settings_sync_plan(src, dest)
        self.assertTrue(plan["would_change"])
        self.assertTrue(plan["preserves_permissions"])
        applied = apply_settings_sync(src, dest)
        merged = json.loads(dest.read_text(encoding="utf-8"))
        self.assertEqual(merged["permissions"]["allow"], ["Bash(local-only)"])
        self.assertEqual(merged["statusLine"]["command"], "bash local-status")
        self.assertIn("SessionStart", merged["hooks"])
        self.assertIn("Stop", merged["hooks"])
        self.assertTrue(applied["applied"])


if __name__ == "__main__":
    unittest.main()
