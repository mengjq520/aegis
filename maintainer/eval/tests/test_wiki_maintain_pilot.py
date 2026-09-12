#!/usr/bin/env python3

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "workflows" / "scripts"))

from aegis_evolution_rollout import _public_input, load_dataset

ROOT = Path(__file__).resolve().parents[3]
PILOT = ROOT / "maintainer" / "eval" / "wiki-maintain" / "pilot"
EXTRACT = PILOT / "extract_skill_refs.py"
SCORE = PILOT / "score_output.py"
EVAL = ROOT / "maintainer" / "eval" / "wiki-maintain" / "offline"
COMPILE = EVAL / "runner.py"
COMPILE_SCORE = EVAL / "score.py"


class WikiMaintainPilotTests(unittest.TestCase):
    def setUp(self) -> None:
        self.dataset = load_dataset(PILOT / "dataset.json")

    def test_inventory_and_family_isolation(self) -> None:
        self.assertFalse(self.dataset.get("business_benefit"))
        self.assertEqual(self.dataset["sample_class"], "framework-domain")
        self.assertEqual(len(self.dataset["cases"]), 20)
        families: dict[str, set[str]] = defaultdict(set)
        for case in self.dataset["cases"]:
            families[str(case["family"])].add(str(case["split"]))
            public = _public_input(case)
            self.assertNotIn("ground_truth", public)
            self.assertNotIn("verify", public)
        self.assertTrue(all(len(splits) == 1 for splits in families.values()), families)

    def test_scorer_separates_success_failure_and_missing_output(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            work = Path(raw)
            expected = "wiki-maintain"
            (work / "output.json").write_text(json.dumps({"skill_refs": ["wiki-maintain"]}) + "\n", encoding="utf-8")
            ok = subprocess.run([sys.executable, str(SCORE), expected], cwd=work, capture_output=True, text=True)
            self.assertEqual(ok.returncode, 0, ok.stderr)
            (work / "output.json").write_text(json.dumps({"skill_refs": ["git-commit"]}) + "\n", encoding="utf-8")
            fail = subprocess.run([sys.executable, str(SCORE), expected], cwd=work, capture_output=True, text=True)
            self.assertEqual(fail.returncode, 1)
            (work / "output.json").unlink()
            missing = subprocess.run([sys.executable, str(SCORE), expected], cwd=work, capture_output=True, text=True)
            self.assertEqual(missing.returncode, 1)

    def test_baseline_misses_validation_graph_family(self) -> None:
        case = next(item for item in self.dataset["cases"] if item["id"] == "check-001")
        with tempfile.TemporaryDirectory() as raw:
            work = Path(raw)
            env = {"AEGIS_CASE_PROMPT": case["prompt"], "PATH": os.environ.get("PATH", "")}
            subprocess.run([sys.executable, str(EXTRACT)], cwd=work, env=env, check=True)
            scored = subprocess.run([sys.executable, str(SCORE), case["ground_truth"]], cwd=work, capture_output=True, text=True)
            self.assertEqual(scored.returncode, 1)
            subprocess.run([sys.executable, str(EXTRACT), "--candidate"], cwd=work, env=env, check=True)
            scored = subprocess.run([sys.executable, str(SCORE), case["ground_truth"]], cwd=work, capture_output=True, text=True)
            self.assertEqual(scored.returncode, 0, scored.stderr)

    def test_skill_file_selects_extract_mode(self) -> None:
        case = next(item for item in self.dataset["cases"] if item["id"] == "check-001")
        with tempfile.TemporaryDirectory() as raw:
            work = Path(raw)
            env = {
                "AEGIS_CASE_PROMPT": case["prompt"],
                "AEGIS_SKILL_PATH": str(PILOT / "SKILL.empty.md"),
                "PATH": os.environ.get("PATH", ""),
            }
            subprocess.run([sys.executable, str(EXTRACT)], cwd=work, env=env, check=True)
            empty = json.loads((work / "output.json").read_text(encoding="utf-8"))
            self.assertEqual(empty["skill_refs"], [])
            env["AEGIS_SKILL_PATH"] = str(PILOT / "SKILL.candidate.md")
            subprocess.run([sys.executable, str(EXTRACT)], cwd=work, env=env, check=True)
            scored = subprocess.run([sys.executable, str(SCORE), case["ground_truth"]], cwd=work, capture_output=True, text=True)
            self.assertEqual(scored.returncode, 0, scored.stderr)

    def test_compile_exam_empty_skill_fails_and_complete_skill_passes(self) -> None:
        exam = load_dataset(EVAL / "dataset.json")
        case = next(item for item in exam["cases"] if item["id"] == "val-001")
        with tempfile.TemporaryDirectory() as raw:
            work = Path(raw)
            env = {
                "AEGIS_CASE_PROMPT": case["prompt"],
                "AEGIS_SKILL_PATH": str(EVAL / "SKILL.empty.md"),
                "PATH": os.environ.get("PATH", ""),
            }
            subprocess.run([sys.executable, str(COMPILE)], cwd=work, env=env, check=True)
            empty = subprocess.run(
                [sys.executable, str(COMPILE_SCORE)], cwd=work, capture_output=True, text=True
            )
            self.assertEqual(empty.returncode, 1)
            payload = json.loads((work / "output.json").read_text(encoding="utf-8"))
            self.assertFalse(payload.get("leaked"))
            self.assertNotIn("SECRET=", json.dumps(payload))
            env["AEGIS_SKILL_PATH"] = str(ROOT / "skills" / "wiki-maintain" / "SKILL.md")
            subprocess.run([sys.executable, str(COMPILE)], cwd=work, env=env, check=True)
            scored = subprocess.run(
                [sys.executable, str(COMPILE_SCORE)], cwd=work, capture_output=True, text=True
            )
            self.assertEqual(scored.returncode, 0, scored.stderr)

    def test_candidate_does_not_split_longer_skill_name(self) -> None:
        case = next(item for item in self.dataset["cases"] if item["id"] == "check-003")
        with tempfile.TemporaryDirectory() as raw:
            work = Path(raw)
            env = {"AEGIS_CASE_PROMPT": case["prompt"], "PATH": os.environ.get("PATH", "")}
            subprocess.run([sys.executable, str(EXTRACT), "--candidate"], cwd=work, env=env, check=True)
            scored = subprocess.run([sys.executable, str(SCORE), case["ground_truth"]], cwd=work, capture_output=True, text=True)
            self.assertEqual(scored.returncode, 0, scored.stderr)


if __name__ == "__main__":
    unittest.main()
