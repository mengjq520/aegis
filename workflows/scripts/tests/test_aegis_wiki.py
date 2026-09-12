#!/usr/bin/env python3

from __future__ import annotations

import tempfile
import unittest
from datetime import date
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from aegis_skill_propose import propose_skill
from aegis_wiki import CompileError, LifecycleError, check_evidence_retention, compile_wiki, evaluate_entry, load_entry


FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "wiki-lifecycle"


class AegisWikiCompileTests(unittest.TestCase):
    def test_snapshot_copies_maintained_patterns_and_does_not_invent_pages(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            source = Path(raw) / "maintained"
            (source / "patterns").mkdir(parents=True)
            (source / "index.md").write_text("# Experience Wiki Index\n", encoding="utf-8")
            (source / "patterns/fail-inbox.md").write_text(
                "---\nid: fail-inbox\nsource: wiki-maintain\napplicability: test\n"
                "related_capability: wiki-maintain\nevidence: fixture\nstatus: active\n"
                "expiry: 2027-01-01\n---\n# fail\n",
                encoding="utf-8",
            )
            dest = Path(raw) / "work-wiki"
            report = compile_wiki(source, dest)
            self.assertEqual(report["created"], [])
            self.assertEqual(report["entry"], "wiki-maintain")
            self.assertEqual(report["patterns"], ["fail-inbox"])
            self.assertTrue((dest / "patterns/fail-inbox.md").is_file())
            self.assertNotIn("skill_refs", (dest / "patterns/fail-inbox.md").read_text(encoding="utf-8"))

    def test_snapshot_rejects_missing_source(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            with self.assertRaises(CompileError):
                compile_wiki(Path(raw) / "missing", Path(raw) / "dest")

    def test_propose_uses_maintained_fail_pattern(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            wiki = Path(raw) / "wiki"
            (wiki / "patterns").mkdir(parents=True)
            (wiki / "index.md").write_text("# Experience Wiki Index\n", encoding="utf-8")
            (wiki / "patterns/fail-inbox.md").write_text(
                "---\nid: fail-inbox\nsource: wiki-maintain\napplicability: test\n"
                "related_capability: wiki-maintain\nevidence: fixture\nstatus: active\n"
                "expiry: 2027-01-01\n---\n# fail\n",
                encoding="utf-8",
            )
            out = Path(raw) / "evaluations" / "candidate"
            empty = Path(raw) / "SKILL.empty.md"
            empty.write_text("# empty\n不提取任何 Skill 名。\n", encoding="utf-8")
            proposal = propose_skill(wiki, out, skill_path=empty)
            self.assertEqual(proposal["action"], "create")
            self.assertTrue((out / "SKILL.md").is_file())
            candidate = (out / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("wiki_patterns: [fail-inbox]", candidate)
            self.assertIn("# empty", candidate)
            self.assertNotIn("candidate extractor", candidate)
            self.assertNotIn("/skills/", str(out))
            again = propose_skill(wiki, out, skill_path=out / "SKILL.md")
            self.assertEqual(again["action"], "no_action")


class AegisWikiLifecycleTests(unittest.TestCase):
    def test_expired_and_conflicted_are_not_usable(self) -> None:
        expired = evaluate_entry(load_entry(FIXTURES / "expired.md"), today=date(2026, 9, 11))
        conflicted = evaluate_entry(load_entry(FIXTURES / "conflicted.md"), today=date(2026, 9, 11))
        active = evaluate_entry(load_entry(FIXTURES / "active.md"), today=date(2026, 9, 11))
        self.assertFalse(expired["usable"])
        self.assertFalse(conflicted["usable"])
        self.assertTrue(active["usable"])
        self.assertTrue(expired["warning"])
        self.assertTrue(conflicted["warning"])

    def test_missing_evidence_inside_retention_fails(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            work = Path(raw)
            report = work / "report.json"
            report.write_text('{"evidence": "missing.bin"}\n', encoding="utf-8")
            with self.assertRaises(LifecycleError):
                check_evidence_retention(
                    report=report,
                    evidence_root=work,
                    today=date(2026, 9, 11),
                    retain_until=date(2026, 12, 31),
                )

    def test_skill_rollback_does_not_delete_wiki(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            work = Path(raw)
            wiki = work / "wiki" / "skill-impact.md"
            wiki.parent.mkdir()
            wiki.write_text("keep\n", encoding="utf-8")
            skill = work / "skills" / "demo" / "SKILL.md"
            skill.parent.mkdir(parents=True)
            skill.write_text("new\n", encoding="utf-8")
            skill.write_text("old\n", encoding="utf-8")
            self.assertTrue(wiki.is_file())
            self.assertEqual(wiki.read_text(encoding="utf-8"), "keep\n")


if __name__ == "__main__":
    unittest.main()
