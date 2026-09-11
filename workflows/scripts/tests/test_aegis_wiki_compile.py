#!/usr/bin/env python3

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from aegis_evolution_rollout import sync_iteration
from aegis_skill_propose import propose_skill
from aegis_trace import record_case_outcome
from aegis_wiki_compile import compile_wiki


class AegisWikiCompileTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.runs = self.root / "runs"
        self.runs.mkdir()
        self.dataset = self.root / "dataset.json"
        self.dataset.write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "dataset_id": "demo",
                    "dataset_version": "v1",
                    "target": "wiki-maintain",
                    "cases": [
                        {"id": "learn-001", "split": "train", "family": "inbox", "prompt": "p1", "ground_truth": "a"},
                        {"id": "learn-002", "split": "train", "family": "inbox", "prompt": "p2", "ground_truth": "b"},
                    ],
                }
            )
            + "\n",
            encoding="utf-8",
        )
        sync_iteration(
            self.runs,
            self.dataset,
            evolution_id="loop-1",
            iteration=1,
            split="train",
            skill_version="empty",
        )
        record_case_outcome(self.runs, evolution_id="loop-1", iteration=1, case_id="learn-001", success=False)
        record_case_outcome(self.runs, evolution_id="loop-1", iteration=1, case_id="learn-002", success=True)
        (self.runs / "raw/evolutions/loop-1/iter-001/cases/learn-001/trace.jsonl").write_text(
            '{"event":"tool_use","secret":"do-not-copy"}\n',
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_compile_groups_by_family_and_keeps_raw_out(self) -> None:
        wiki = self.root / "wiki"
        report = compile_wiki(
            self.runs,
            evolution_id="loop-1",
            iteration=1,
            wiki_dir=wiki,
            dataset=json.loads(self.dataset.read_text(encoding="utf-8")),
        )
        self.assertIn("fail-inbox", report["created"])
        self.assertIn("success-inbox", report["created"])
        fail_page = (wiki / "patterns/fail-inbox.md").read_text(encoding="utf-8")
        self.assertNotIn("do-not-copy", fail_page)
        self.assertIn("learn-001", fail_page)
        self.assertIn("根因摘要", fail_page)
        self.assertIn("events=", fail_page)
        self.assertIn("related_capability: wiki-maintain", fail_page)
        compile_wiki(
            self.runs,
            evolution_id="loop-1",
            iteration=1,
            wiki_dir=wiki,
            dataset=json.loads(self.dataset.read_text(encoding="utf-8")),
        )
        self.assertEqual(fail_page.count("learn-001"), (wiki / "patterns/fail-inbox.md").read_text(encoding="utf-8").count("learn-001"))

    def test_propose_writes_purpose_off_discovery_path(self) -> None:
        wiki = self.root / "wiki"
        compile_wiki(
            self.runs,
            evolution_id="loop-1",
            iteration=1,
            wiki_dir=wiki,
            dataset=json.loads(self.dataset.read_text(encoding="utf-8")),
        )
        out = self.root / "evaluations" / "candidate"
        empty = self.root / "SKILL.empty.md"
        empty.write_text("# empty\n不提取任何 Skill 名。\n", encoding="utf-8")
        proposal = propose_skill(
            wiki,
            out,
            skill_path=empty,
            runs_dir=self.runs,
            evolution_id="loop-1",
            iteration=1,
        )
        self.assertEqual(proposal["action"], "create")
        self.assertTrue(proposal["read_skill"])
        self.assertTrue(proposal["read_wiki"])
        self.assertTrue(proposal["read_traces"])
        self.assertTrue((out / "SKILL.md").is_file())
        self.assertTrue((out / "PURPOSE.md").is_file())
        purpose = (out / "PURPOSE.md").read_text(encoding="utf-8")
        skill = (out / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("fail-inbox", purpose)
        self.assertIn("learn-001", purpose)
        self.assertIn("提案依据", skill)
        self.assertNotIn("/skills/", str(out))
        again = propose_skill(wiki, out, skill_path=out / "SKILL.md")
        self.assertEqual(again["action"], "no_action")


if __name__ == "__main__":
    unittest.main()
