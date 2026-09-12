#!/usr/bin/env python3

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from aegis_evolution_dataset import export_from_runs, make_loop_defaults
from aegis_wikiskill_loop import run_loop

ROOT = Path(__file__).resolve().parents[3]
DEFAULTS = ROOT / "maintainer/eval/wiki-maintain/pilot/defaults.json"

DERIVED_RECORD = """# task

| 任务编号 | {task_id} |
| 入口 | /do-task |
| 任务状态 | COMPLETED |

## 能力发现与影响分析

- 匹配 Skill：wiki-maintain
- WHAT：compile experience for {task_id}
"""


class AegisWikiSkillLoopTests(unittest.TestCase):
    def test_closed_loop_compiles_wiki_and_does_not_publish(self) -> None:
        defaults = json.loads(DEFAULTS.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as raw:
            work = Path(raw)
            report = run_loop(work, defaults, ROOT)
            self.assertTrue(report["compile"]["suggest_add_capability"])
            self.assertEqual(report["proposal"]["action"], "create")
            self.assertTrue((work / "wiki/index.md").is_file())
            self.assertTrue((work / "candidate/PURPOSE.md").is_file())
            self.assertEqual(report["validation"]["decision"], "Accepted")
            self.assertEqual(report["holdout"]["verdict"], "evaluation_only")
            self.assertFalse(report["publication_authorized"])
            self.assertFalse(report["business_benefit_claimed"])
            self.assertTrue(report["wiki_persisted"])
            self.assertFalse((ROOT / "skills/wiki-maintain/PURPOSE.md").exists())
            self.assertTrue(report["skill_update_recommended"])
            self.assertFalse(report["skill_published"])
            self.assertTrue(report["read_sources"]["skill"])
            self.assertTrue(report["read_sources"]["wiki"])
            self.assertTrue(report["read_sources"]["traces"])
            self.assertTrue((work / "current/SKILL.md").is_file())
            self.assertIn("validation=", (work / "wiki/logs.md").read_text(encoding="utf-8"))

    def test_evolve_entry_calls_loop_and_retire_playbooks(self) -> None:
        evolve = ROOT / "workflows/skill-evolve.yml"
        text = evolve.read_text(encoding="utf-8")
        self.assertIn("aegis_wikiskill_loop.py", text)
        self.assertIn("aegis-capability-adopt.py", text)
        self.assertFalse((ROOT / "workflows/skill-evaluation.yml").exists())
        self.assertFalse((ROOT / "workflows/skill-evolution-train.yml").exists())
        self.assertIn("persist-wiki", text)
        self.assertIn("aegis_wikiskill_loop.py", text)
        self.assertIn("aegis_evolution_dataset.py", text)
        self.assertIn("pick-target", text)
        self.assertIn("make-defaults", text)
        self.assertIn("wiki-maintain", text)
        self.assertIn("唯一入口", text)
        self.assertIn("maintainer/eval/<target>/offline/runner.py", text)
        self.assertIn("related_capability", text)
        self.assertIn("--dataset", text)
        self.assertIn("evolution-steward.md", text)
        self.assertIn("use_fixture=true", text)
        self.assertNotIn("maintainer/eval/wiki-maintain/pilot/defaults.json", text)
        self.assertEqual(text.count("- name:"), 3)

    def test_task_derived_defaults_run_without_pilot_dir(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            runs = Path(raw) / "runs"
            runs.mkdir()
            for task_id in ("T-001", "T-002", "T-003"):
                (runs / ("%s.md" % task_id)).write_text(
                    DERIVED_RECORD.format(task_id=task_id),
                    encoding="utf-8",
                )
                trace_dir = runs / "raw" / task_id
                trace_dir.mkdir(parents=True)
                (trace_dir / "trace.jsonl").write_text(
                    json.dumps({"event": "tool_use", "tool_name": "Read"}) + "\n",
                    encoding="utf-8",
                )
            exported = export_from_runs(runs, target="wiki-maintain")
            self.assertTrue(exported["ready"])
            dataset = Path(raw) / "derived.json"
            dataset.write_text(json.dumps(exported["dataset"], ensure_ascii=False), encoding="utf-8")
            out = Path(raw) / "defaults"
            defaults = make_loop_defaults(
                target="wiki-maintain",
                dataset=dataset,
                output_dir=out,
                repo_root=ROOT,
            )
            empty_wiki = Path(raw) / "maintained-wiki"
            (empty_wiki / "patterns").mkdir(parents=True)
            (empty_wiki / "index.md").write_text("# Experience Wiki Index\n", encoding="utf-8")
            defaults["wiki"] = str(empty_wiki)
            work = Path(raw) / "work"
            report = run_loop(work, defaults, ROOT)
            self.assertEqual(report["sample_class"], "task-derived")
            self.assertEqual(report["proposal"]["action"], "no_action")
            self.assertFalse(report["publication_authorized"])
            self.assertFalse(report["skill_published"])
            self.assertNotIn("pilot_dir", defaults)

    def test_run_loop_requires_dataset_runner_empty_skill(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            with self.assertRaises(ValueError):
                run_loop(Path(raw), {"pilot_skill": "git-commit"}, ROOT)

    def test_second_round_stops_when_working_skill_covers_failures(self) -> None:
        defaults = json.loads(DEFAULTS.read_text(encoding="utf-8"))
        defaults["rounds"] = 2
        with tempfile.TemporaryDirectory() as raw:
            work = Path(raw)
            persist = work / "persist-wiki"
            report = run_loop(work, defaults, ROOT, persist_wiki=persist)
            self.assertGreaterEqual(report["round_count"], 2)
            self.assertEqual(report["rounds"][1]["proposal"]["action"], "no_action")
            self.assertEqual(report["validation"]["decision"], "Accepted")
            self.assertTrue((persist / "logs.md").is_file())
            self.assertIn("published=false", (persist / "logs.md").read_text(encoding="utf-8"))
            self.assertFalse((ROOT / "skills/wiki-maintain/PURPOSE.md").exists())


if __name__ == "__main__":
    unittest.main()
