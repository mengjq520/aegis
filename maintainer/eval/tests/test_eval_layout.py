#!/usr/bin/env python3
"""Guard: eval assets exist only under maintainer/eval/."""

from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
EVAL_ROOT = ROOT / "maintainer" / "eval"


class EvalLayoutTests(unittest.TestCase):
    def test_no_skill_embedded_eval_dirs(self) -> None:
        offenders = sorted(path for path in (ROOT / "skills").glob("*/eval") if path.is_dir())
        self.assertFalse(offenders, "move to maintainer/eval/<skill>/offline: %s" % offenders)

    def test_no_workflows_eval_tree(self) -> None:
        self.assertFalse((ROOT / "workflows" / "eval").exists())

    def test_no_embedded_workflow_script_tests(self) -> None:
        self.assertFalse((ROOT / "workflows" / "scripts" / "tests").exists())

    def test_no_legacy_pilot_fixtures_under_workflows(self) -> None:
        legacy = ROOT / "workflows" / "scripts" / "fixtures" / "wiki-maintain-pilot"
        self.assertFalse(legacy.exists(), "moved to maintainer/eval/wiki-maintain/pilot")

    def test_registered_skills_have_offline_exam(self) -> None:
        for name in ("dev-workitem", "git-commit", "wiki-maintain"):
            offline = EVAL_ROOT / name / "offline"
            for filename in ("runner.py", "score.py", "dataset.json"):
                self.assertTrue((offline / filename).is_file(), "%s missing %s" % (name, filename))


if __name__ == "__main__":
    unittest.main()
