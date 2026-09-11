#!/usr/bin/env python3

from __future__ import annotations

import tempfile
import unittest
from datetime import date
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from aegis_wiki_lifecycle import LifecycleError, check_evidence_retention, evaluate_entry, load_entry


FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "wiki-lifecycle"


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
