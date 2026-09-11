#!/usr/bin/env python3

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from aegis_wikiskill_loop import run_loop

ROOT = Path(__file__).resolve().parents[3]
DEFAULTS = ROOT / "workflows/scripts/fixtures/wiki-maintain-pilot/defaults.json"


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
        self.assertIn("--dataset", text)
        self.assertIn("evolution-steward.md", text)
        self.assertEqual(text.count("- name:"), 3)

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
