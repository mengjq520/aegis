#!/usr/bin/env python3

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from aegis_evolution_dataset import export_from_runs, score_output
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
            self._write_task(runs, "T-001", "git-commit")
            self._write_task(runs, "T-002", "wiki-maintain")
            self._write_task(runs, "T-003", "dev-inbox")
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
            self._write_task(runs, "T-001", "git-commit")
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
