#!/usr/bin/env python3

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from aegis_evolution_dataset import (
    DatasetError,
    export_from_runs,
    make_loop_defaults,
    pick_evolution_target,
    score_output,
    skills_from_trace,
    writeback_skills,
)
from aegis_evolution_rollout import load_dataset


RECORD = """# task

| 任务编号 | {task_id} |
| 入口 | /do-task |
| 任务状态 | COMPLETED |

## 能力发现与影响分析

- 匹配 Skill：{skill}
- WHAT：{what}
"""


class AegisEvolutionDatasetTests(unittest.TestCase):
    def _write_task(self, runs: Path, task_id: str, skill: str, secret: str = "do-not-copy") -> None:
        (runs / ("%s.md" % task_id)).write_text(
            RECORD.format(task_id=task_id, skill=skill, what="fix hook path for %s" % task_id),
            encoding="utf-8",
        )
        raw = runs / "raw" / task_id
        raw.mkdir(parents=True)
        (raw / "trace.jsonl").write_text(
            json.dumps({"event": "tool_use", "tool_name": "Read", "secret": secret}) + "\n",
            encoding="utf-8",
        )

    def test_export_ready_dataset_keeps_raw_out_of_prompt(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            runs = Path(raw)
            self._write_task(runs, "T-001", "wiki-maintain")
            self._write_task(runs, "T-002", "wiki-maintain")
            self._write_task(runs, "T-003", "wiki-maintain")
            result = export_from_runs(runs, target="wiki-maintain")
            self.assertTrue(result["ready"])
            self.assertFalse(result["business_benefit_claimed"])
            splits = {case["split"] for case in result["dataset"]["cases"]}
            self.assertEqual(splits, {"train", "validation", "holdout"})
            prompt = "\n".join(case["prompt"] for case in result["dataset"]["cases"])
            self.assertNotIn("do-not-copy", prompt)
            out = runs / "dataset.json"
            out.write_text(json.dumps(result["dataset"], ensure_ascii=False), encoding="utf-8")
            loaded = load_dataset(out)
            self.assertEqual(loaded["dataset_id"], "task-derived-wiki-maintain")

    def test_export_prompt_lists_only_used_skills(self) -> None:
        dirty = """# task

| 任务编号 | T-001 |
| 入口 | dev-workitem 模式 B（用户直接给任务号） |
| 任务状态 | COMPLETED（AEGIS 闭环） |

## 能力发现与影响分析

- 匹配 Skill：git-commit
- WHAT：fix hook
"""
        with tempfile.TemporaryDirectory() as raw:
            runs = Path(raw)
            (runs / "T-001.md").write_text(dirty, encoding="utf-8")
            raw_dir = runs / "raw" / "T-001"
            raw_dir.mkdir(parents=True)
            (raw_dir / "trace.jsonl").write_text(
                json.dumps({"event": "tool_use", "tool_name": "Read"}) + "\n",
                encoding="utf-8",
            )
            self._write_task(runs, "T-002", "git-commit")
            self._write_task(runs, "T-003", "git-commit")
            result = export_from_runs(runs, target="git-commit")
            prompt = {case["id"]: case["prompt"] for case in result["dataset"]["cases"]}["T-001"]
            self.assertIn("used skills: git-commit", prompt)
            self.assertIn("status=COMPLETED.", prompt)
            self.assertNotIn("dev-workitem", prompt)
            self.assertNotIn("模式", prompt)
            self.assertNotIn("entry=", prompt)
            self.assertNotIn("WHAT:", prompt)

    def test_export_insufficient_when_fewer_than_three(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            runs = Path(raw)
            self._write_task(runs, "T-001", "git-commit")
            self._write_task(runs, "T-002", "wiki-maintain")
            result = export_from_runs(runs, target="wiki-maintain")
            self.assertFalse(result["ready"])
            self.assertEqual(result["dataset"]["cases"], [])

    def test_skips_sample_fixture_and_in_progress(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            runs = Path(raw)
            self._write_task(runs, "T-001", "wiki-maintain")
            (runs / "T-FIX.md").write_text(
                "<!-- aegis:sample-fixture -->\n" + RECORD.format(task_id="T-FIX", skill="git-commit", what="x"),
                encoding="utf-8",
            )
            (runs / "raw/T-FIX").mkdir(parents=True)
            (runs / "raw/T-FIX/trace.jsonl").write_text('{"event":"tool_use"}\n', encoding="utf-8")
            (runs / "T-WIP.md").write_text(
                RECORD.format(task_id="T-WIP", skill="git-commit", what="x").replace("COMPLETED", "EXECUTING"),
                encoding="utf-8",
            )
            (runs / "raw/T-WIP").mkdir(parents=True)
            (runs / "raw/T-WIP/trace.jsonl").write_text('{"event":"tool_use"}\n', encoding="utf-8")
            result = export_from_runs(runs, target="wiki-maintain")
            self.assertFalse(result["ready"])
            self.assertEqual(result["eligible"], 1)

    def _write_trace(self, runs: Path, task_id: str, events: list[dict]) -> None:
        raw = runs / "raw" / task_id
        raw.mkdir(parents=True, exist_ok=True)
        (raw / "trace.jsonl").write_text(
            "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in events),
            encoding="utf-8",
        )

    def test_trace_reads_skill_tool_input_not_read_path(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            runs = Path(raw)
            self._write_trace(
                runs,
                "T-100",
                [
                    {
                        "event": "tool_use",
                        "tool_name": "Skill",
                        "tool_input": {"skill": "dev-workitem", "args": "T-100"},
                    },
                    {
                        "event": "tool_use",
                        "tool_name": "Read",
                        "tool_input": {"file_path": "/x/skills/git-commit/SKILL.md"},
                    },
                    {
                        "event": "tool_use",
                        "tool_name": "Read",
                        "tool_input": {"file_path": "/x/skills/dev-workitem/references/platform-integration.md"},
                    },
                ],
            )
            self.assertEqual(
                skills_from_trace(runs / "raw/T-100/trace.jsonl", "T-100"),
                ["dev-workitem", "git-commit"],
            )

    def test_trace_counts_skill_tool_in_this_file(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            runs = Path(raw)
            self._write_trace(
                runs,
                "T-200",
                [
                    {
                        "event": "tool_use",
                        "tool_name": "Skill",
                        "tool_input": {"skill": "dev-workitem", "args": "T-999"},
                    },
                    {
                        "event": "tool_use",
                        "tool_name": "Skill",
                        "tool_input": {"skill": "platform-integration", "args": "T-200"},
                    },
                    {
                        "event": "tool_use",
                        "tool_name": "Skill",
                        "tool_input": {"skill": "git-commit", "args": "T-200"},
                    },
                ],
            )
            self.assertEqual(
                skills_from_trace(runs / "raw/T-200/trace.jsonl", "T-200"),
                ["dev-workitem", "git-commit"],
            )

    def test_trace_counts_read_skill_md_and_git_commit_script(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            runs = Path(raw)
            self._write_trace(
                runs,
                "T-400",
                [
                    {
                        "event": "tool_use",
                        "tool_name": "Read",
                        "tool_input": {"file_path": "/proj/.claude/skills/dev-backfill/SKILL.md"},
                    },
                    {
                        "event": "tool_use",
                        "tool_name": "Read",
                        "tool_input": {
                            "file_path": "/proj/.claude/skills/dev-workitem/references/task-query.md"
                        },
                    },
                    {
                        "event": "tool_use",
                        "tool_name": "Bash",
                        "tool_input": {"command": "sh /proj/.claude/skills/git-commit/script/git-commit.sh"},
                    },
                    {
                        "event": "tool_use",
                        "tool_name": "Read",
                        "tool_input": {"file_path": "/Users/me/.claude/skills/hook-development/SKILL.md"},
                    },
                ],
            )
            self.assertEqual(
                skills_from_trace(runs / "raw/T-400/trace.jsonl", "T-400"),
                ["dev-workitem", "git-commit"],
            )

    def test_trace_ignores_skill_md_when_same_skill_was_edited(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            runs = Path(raw)
            self._write_trace(
                runs,
                "T-500",
                [
                    {
                        "event": "tool_use",
                        "tool_name": "Read",
                        "tool_input": {"file_path": "/proj/skills/wiki-maintain/SKILL.md"},
                    },
                    {
                        "event": "tool_use",
                        "tool_name": "Write",
                        "tool_input": {"file_path": "/proj/skills/wiki-maintain/SKILL.md"},
                    },
                ],
            )
            self.assertEqual(skills_from_trace(runs / "raw/T-500/trace.jsonl", "T-500"), [])

    def test_writeback_fills_matched_skill_from_trace(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            runs = Path(raw)
            (runs / "T-300.md").write_text(
                "| 任务编号 | T-300 |\n| 任务状态 | COMPLETED |\n",
                encoding="utf-8",
            )
            self._write_trace(
                runs,
                "T-300",
                [{"event": "tool_use", "tool_name": "Skill", "tool_input": {"skill": "dev-backfill", "args": "T-300"}}],
            )
            result = writeback_skills(runs)
            self.assertEqual(result["updated"], 1)
            text = (runs / "T-300.md").read_text(encoding="utf-8")
            self.assertIn("- 匹配 Skill：dev-workitem", text)
            self.assertNotIn("platform-integration", text)

    def test_recorded_legacy_skill_names_are_canonicalized(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            runs = Path(raw)
            for task_id, skill in (
                ("T-001", "dev-inbox"),
                ("T-002", "dev-clarify"),
                ("T-003", "dev-backfill"),
            ):
                self._write_task(runs, task_id, skill)
            picked = pick_evolution_target(runs)
            self.assertEqual(picked["target"], "dev-workitem")
            self.assertEqual(picked["counts"], {"dev-workitem": 3})
            self.assertTrue(picked["ready"])

    def test_export_uses_trace_skill_when_record_blank(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            runs = Path(raw)
            for task_id, skill in (("T-001", "git-commit"), ("T-002", "git-commit"), ("T-003", "git-commit")):
                (runs / ("%s.md" % task_id)).write_text(
                    "| 任务编号 | %s |\n| 任务状态 | COMPLETED（AEGIS 闭环；平台未置完成） |\n" % task_id,
                    encoding="utf-8",
                )
                self._write_trace(
                    runs,
                    task_id,
                    [{"event": "tool_use", "tool_name": "Skill", "tool_input": {"skill": skill, "args": task_id}}],
                )
            result = export_from_runs(runs, target="git-commit")
            self.assertTrue(result["ready"])
            self.assertEqual(result["eligible"], 3)
            truths = {case["id"]: case["ground_truth"] for case in result["dataset"]["cases"]}
            self.assertEqual(truths["T-001"], "git-commit")

    def test_export_ignores_story_class_in_matched_field(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            runs = Path(raw)
            (runs / "T-001.md").write_text(
                RECORD.format(task_id="T-001", skill="无匹配 Skill；platform-integration 类", what="x"),
                encoding="utf-8",
            )
            self._write_trace(
                runs,
                "T-001",
                [{"event": "tool_use", "tool_name": "Skill", "tool_input": {"skill": "dev-workitem", "args": "T-001"}}],
            )
            (runs / "T-002.md").write_text(RECORD.format(task_id="T-002", skill="dev-workitem", what="x"), encoding="utf-8")
            self._write_trace(runs, "T-002", [{"event": "tool_use", "tool_name": "Read"}])
            (runs / "T-003.md").write_text(RECORD.format(task_id="T-003", skill="dev-workitem", what="x"), encoding="utf-8")
            self._write_trace(runs, "T-003", [{"event": "tool_use", "tool_name": "Read"}])
            result = export_from_runs(runs, target="dev-workitem")
            self.assertTrue(result["ready"])
            truths = {case["id"]: case["ground_truth"] for case in result["dataset"]["cases"]}
            self.assertEqual(truths["T-001"], "dev-workitem")
            self.assertNotIn("platform-integration", truths["T-001"])

    def test_pick_target_uses_most_frequent_then_latest(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            runs = Path(raw)
            self._write_task(runs, "T-001", "git-commit")
            self._write_task(runs, "T-002", "git-commit")
            self._write_task(runs, "T-003", "dev-backfill")
            picked = pick_evolution_target(runs)
            self.assertEqual(picked["target"], "git-commit")
            self.assertFalse(picked["ready"])
            self.assertFalse(picked["use_fixture"])
            result = export_from_runs(runs, target=picked["target"])
            self.assertEqual(result["eligible"], 2)

    def test_make_loop_defaults_requires_task_exam(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            runs = Path(raw)
            self._write_task(runs, "T-001", "git-commit")
            self._write_task(runs, "T-002", "git-commit")
            self._write_task(runs, "T-003", "git-commit")
            exported = export_from_runs(runs, target="git-commit")
            dataset = runs / "derived.json"
            dataset.write_text(json.dumps(exported["dataset"], ensure_ascii=False), encoding="utf-8")
            with self.assertRaises(DatasetError) as caught:
                make_loop_defaults(
                    target="git-commit",
                    dataset=dataset,
                    output_dir=runs / "loop-defaults",
                    repo_root=Path(__file__).resolve().parents[3],
                )
            self.assertIn("PendingEvaluation", str(caught.exception))
            self.assertIn("git-commit", str(caught.exception))

    def test_make_loop_defaults_uses_wiki_maintain_exam(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            runs = Path(raw)
            self._write_task(runs, "T-001", "wiki-maintain")
            self._write_task(runs, "T-002", "wiki-maintain")
            self._write_task(runs, "T-003", "wiki-maintain")
            exported = export_from_runs(runs, target="wiki-maintain")
            dataset = runs / "derived.json"
            dataset.write_text(json.dumps(exported["dataset"], ensure_ascii=False), encoding="utf-8")
            out = runs / "loop-defaults"
            defaults = make_loop_defaults(
                target="wiki-maintain",
                dataset=dataset,
                output_dir=out,
                repo_root=Path(__file__).resolve().parents[3],
            )
            self.assertEqual(defaults["pilot_skill"], "wiki-maintain")
            self.assertNotIn("pilot_dir", defaults)
            self.assertIn("maintainer/eval/wiki-maintain/offline/runner.py", defaults["runner"])
            self.assertNotIn("extract_skill_refs", defaults["runner"])
            self.assertEqual(defaults["model"], "offline-compile-v1")
            self.assertTrue((out / "defaults.json").is_file())
            self.assertTrue((out / "exam-dataset.json").is_file())

    def test_score_matches_output_json(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            work = Path(raw)
            (work / "output.json").write_text(
                json.dumps({"skill_refs": ["git-commit"]}) + "\n",
                encoding="utf-8",
            )
            cwd = Path.cwd()
            try:
                import os

                os.chdir(work)
                self.assertEqual(score_output("git-commit"), 0)
                self.assertEqual(score_output("wiki-maintain"), 1)
            finally:
                os.chdir(cwd)


if __name__ == "__main__":
    unittest.main()
