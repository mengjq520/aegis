#!/usr/bin/env python3
"""Subprocess tests for the standalone Skill result evaluator."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence


ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "workflows" / "scripts" / "aegis-skill-eval.py"


class AegisSkillEvalCliTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory(prefix="aegis-skill-eval-")
        self.work = Path(self.temp_dir.name)
        self.manifest_path = self.work / "manifest.json"
        self.baseline_path = self.work / "baseline.json"
        self.candidate_path = self.work / "candidate.json"
        self.output_path = self.work / "report.json"

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def _write_json(self, path: Path, value: Any) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def _write_evidence(self, path: Path, content: str = "actual execution evidence\n") -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def _manifest(self, **overrides: Any) -> Dict[str, Any]:
        value: Dict[str, Any] = {
            "schema_version": 1,
            "dataset_id": "task-family",
            "dataset_version": "dataset-v1",
            "target": "example-skill",
            "min_success_delta": 0,
            "max_regressions": 0,
            "cases": [
                {"id": "train-1", "split": "train"},
                {"id": "validation-1", "split": "validation"},
                {"id": "validation-2", "split": "validation"},
                {"id": "holdout-1", "split": "holdout"},
            ],
        }
        value.update(overrides)
        return value

    def _records(
        self,
        split: str,
        successes: Iterable[bool],
        prefix: str,
        critical_errors: Optional[Iterable[int]] = None,
    ) -> List[Dict[str, Any]]:
        ids = {
            "validation": ["validation-1", "validation-2"],
            "holdout": ["holdout-1"],
        }[split]
        critical = list(critical_errors or [0] * len(ids))
        result: List[Dict[str, Any]] = []
        for index, (case_id, success) in enumerate(zip(ids, successes)):
            evidence_name = f"evidence/{prefix}-{case_id}.txt"
            self._write_evidence(self.work / evidence_name, f"{prefix} evidence for {case_id}\n")
            result.append(
                {
                    "case_id": case_id,
                    "success": success,
                    "critical_errors": critical[index],
                    "tool_calls": 2 + index,
                    "tokens": 100 + index,
                    "duration_seconds": 1.5 + index,
                    "evidence": evidence_name,
                }
            )
        return result

    def _result(
        self,
        split: str = "validation",
        successes: Sequence[bool] = (False, False),
        prefix: str = "run",
        skill_version: str = "v1",
        **overrides: Any,
    ) -> Dict[str, Any]:
        value: Dict[str, Any] = {
            "schema_version": 1,
            "target": "example-skill",
            "skill_version": skill_version,
            "model": "model-v1",
            "environment": "env-v1",
            "budget": "budget-v1",
            "dataset_id": "task-family",
            "dataset_version": "dataset-v1",
            "split": split,
            "records": self._records(split, successes, prefix, overrides.pop("critical_errors", None)),
        }
        value.update(overrides)
        return value

    def _prepare(
        self,
        baseline_successes: Sequence[bool] = (False, False),
        candidate_successes: Sequence[bool] = (True, True),
        split: str = "validation",
        candidate_skill: str = "v2",
        candidate_overrides: Optional[Dict[str, Any]] = None,
        manifest_overrides: Optional[Dict[str, Any]] = None,
    ) -> None:
        self._write_json(self.manifest_path, self._manifest(**(manifest_overrides or {})))
        self._write_json(
            self.baseline_path,
            self._result(split, baseline_successes, "baseline", "v1"),
        )
        self._write_json(
            self.candidate_path,
            self._result(
                split,
                candidate_successes,
                "candidate",
                candidate_skill,
                **(candidate_overrides or {}),
            ),
        )

    def _run(self, output: Optional[Path] = None) -> subprocess.CompletedProcess[str]:
        output = output or self.output_path
        return subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "compare",
                "--manifest",
                str(self.manifest_path),
                "--baseline",
                str(self.baseline_path),
                "--candidate",
                str(self.candidate_path),
                "--output",
                str(output),
            ],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=False,
        )

    def _load_report(self) -> Dict[str, Any]:
        return json.loads(self.output_path.read_text(encoding="utf-8"))

    def test_improvement_is_accepted_and_report_contains_hashes_cost_and_per_case(self) -> None:
        self._prepare()
        completed = self._run()
        self.assertEqual(completed.returncode, 0, completed.stderr)
        report = self._load_report()
        self.assertEqual(report["decision"], "Accepted")
        self.assertEqual(report["success_rate"]["delta"], 1.0)
        self.assertEqual(report["regression_count"], 0)
        self.assertEqual(len(report["per_case"]), 2)
        self.assertEqual(report["verdict"], "validation")
        self.assertFalse(report["publication_authorized"])
        self.assertEqual(
            report["input_sha256"]["manifest"],
            hashlib.sha256(self.manifest_path.read_bytes()).hexdigest(),
        )
        self.assertRegex(report["per_case"][0]["candidate"]["evidence_sha256"], r"^[0-9a-f]{64}$")
        self.assertIn("tokens", report["cost"]["delta"])

    def test_tie_is_rejected(self) -> None:
        self._prepare(baseline_successes=(True, False), candidate_successes=(True, False))
        completed = self._run()
        self.assertEqual(completed.returncode, 1, completed.stderr)
        self.assertEqual(self._load_report()["decision"], "Rejected")

    def test_regression_is_rejected_and_listed(self) -> None:
        self._prepare(baseline_successes=(True, False), candidate_successes=(False, True))
        completed = self._run()
        self.assertEqual(completed.returncode, 1, completed.stderr)
        report = self._load_report()
        self.assertEqual(report["decision"], "Rejected")
        self.assertEqual(report["regression_count"], 1)
        self.assertEqual(report["regressions"][0]["case_id"], "validation-1")

    def test_candidate_critical_error_rejects_even_when_success_improves(self) -> None:
        self._prepare(
            candidate_overrides={"critical_errors": [1, 0]},
        )
        completed = self._run()
        self.assertEqual(completed.returncode, 1, completed.stderr)
        report = self._load_report()
        self.assertEqual(report["decision"], "Rejected")
        self.assertFalse(report["criteria"]["candidate_critical_errors_zero"])

    def test_metadata_mismatch_is_invalid(self) -> None:
        self._prepare(candidate_overrides={"model": "model-v2"})
        completed = self._run()
        self.assertEqual(completed.returncode, 2)
        self.assertFalse(self.output_path.exists())
        self.assertIn("model", completed.stderr)

    def test_identity_mismatch_blocks_same_condition(self) -> None:
        self._prepare(candidate_overrides={"identity_mismatch": True, "observed_model": "other-model"})
        completed = self._run()
        self.assertEqual(completed.returncode, 2)
        self.assertIn("same-condition", completed.stderr)

    def test_missing_case_is_invalid(self) -> None:
        self._prepare()
        candidate = json.loads(self.candidate_path.read_text(encoding="utf-8"))
        candidate["records"].pop()
        self._write_json(self.candidate_path, candidate)
        completed = self._run()
        self.assertEqual(completed.returncode, 2)
        self.assertFalse(self.output_path.exists())
        self.assertIn("missing", completed.stderr)

    def test_duplicate_case_is_invalid(self) -> None:
        self._prepare()
        candidate = json.loads(self.candidate_path.read_text(encoding="utf-8"))
        candidate["records"][1]["case_id"] = candidate["records"][0]["case_id"]
        self._write_json(self.candidate_path, candidate)
        completed = self._run()
        self.assertEqual(completed.returncode, 2)
        self.assertFalse(self.output_path.exists())
        self.assertIn("duplicate", completed.stderr)

    def test_split_leak_is_invalid(self) -> None:
        self._prepare()
        candidate = json.loads(self.candidate_path.read_text(encoding="utf-8"))
        candidate["records"][0]["case_id"] = "holdout-1"
        self._write_json(self.candidate_path, candidate)
        completed = self._run()
        self.assertEqual(completed.returncode, 2)
        self.assertFalse(self.output_path.exists())
        self.assertIn("missing", completed.stderr)

    def test_missing_evidence_is_invalid(self) -> None:
        self._prepare()
        candidate = json.loads(self.candidate_path.read_text(encoding="utf-8"))
        candidate["records"][0]["evidence"] = "evidence/does-not-exist.txt"
        self._write_json(self.candidate_path, candidate)
        completed = self._run()
        self.assertEqual(completed.returncode, 2)
        self.assertFalse(self.output_path.exists())
        self.assertIn("evidence", completed.stderr)

    def test_nan_and_wrong_type_are_invalid(self) -> None:
        self._prepare()
        candidate_text = self.candidate_path.read_text(encoding="utf-8")
        candidate_text = candidate_text.replace('"tokens": 100', '"tokens": NaN', 1)
        self.candidate_path.write_text(candidate_text, encoding="utf-8")
        completed = self._run()
        self.assertEqual(completed.returncode, 2)
        self.assertFalse(self.output_path.exists())

        self._prepare()
        candidate = json.loads(self.candidate_path.read_text(encoding="utf-8"))
        candidate["records"][0]["tokens"] = "100"
        self._write_json(self.candidate_path, candidate)
        completed = self._run()
        self.assertEqual(completed.returncode, 2)
        self.assertFalse(self.output_path.exists())
        self.assertIn("tokens", completed.stderr)

    def test_holdout_improvement_is_evaluation_only_and_not_publishable(self) -> None:
        self._prepare(
            split="holdout",
            baseline_successes=(False,),
            candidate_successes=(True,),
        )
        completed = self._run()
        self.assertEqual(completed.returncode, 0, completed.stderr)
        report = self._load_report()
        self.assertEqual(report["decision"], "Accepted")
        self.assertEqual(report["verdict"], "evaluation_only")
        self.assertFalse(report["publication_authorized"])
        self.assertIn("never grants", report["publication_note"])

    def test_duplicate_json_keys_are_invalid(self) -> None:
        self._prepare()
        candidate_text = self.candidate_path.read_text(encoding="utf-8")
        candidate_text = candidate_text.replace('"schema_version": 1,', '"schema_version": 1,\n  "schema_version": 1,', 1)
        self.candidate_path.write_text(candidate_text, encoding="utf-8")
        completed = self._run()
        self.assertEqual(completed.returncode, 2)
        self.assertFalse(self.output_path.exists())
        self.assertIn("duplicate", completed.stderr)

    def test_evidence_cannot_reference_manifest_or_result_file(self) -> None:
        self._prepare()
        candidate = json.loads(self.candidate_path.read_text(encoding="utf-8"))
        candidate["records"][0]["evidence"] = "baseline.json"
        self._write_json(self.candidate_path, candidate)
        completed = self._run()
        self.assertEqual(completed.returncode, 2)
        self.assertFalse(self.output_path.exists())
        self.assertIn("manifest or a result", completed.stderr)

    def test_output_cannot_overwrite_input_or_evidence(self) -> None:
        self._prepare()
        completed = self._run(output=self.baseline_path)
        self.assertEqual(completed.returncode, 2)
        self.assertIn("already exists", completed.stderr)

        evidence_path = self.work / "evidence" / "candidate-validation-1.txt"
        completed = self._run(output=evidence_path)
        self.assertEqual(completed.returncode, 2)
        self.assertIn("already exists", completed.stderr)

    def test_existing_report_is_not_overwritten(self) -> None:
        self._prepare()
        self.output_path.write_text("historical report\n", encoding="utf-8")
        completed = self._run()
        self.assertEqual(completed.returncode, 2)
        self.assertEqual(self.output_path.read_text(encoding="utf-8"), "historical report\n")

    def test_manifest_must_have_nonempty_all_three_splits(self) -> None:
        manifest = self._manifest(
            cases=[
                {"id": "validation-1", "split": "validation"},
                {"id": "holdout-1", "split": "holdout"},
            ]
        )
        self._write_json(self.manifest_path, manifest)
        self._write_json(self.baseline_path, {})
        self._write_json(self.candidate_path, {})
        completed = self._run()
        self.assertEqual(completed.returncode, 2)
        self.assertFalse(self.output_path.exists())
        self.assertIn("non-empty", completed.stderr)

    def test_min_success_delta_is_strict(self) -> None:
        self._prepare(
            baseline_successes=(False, False),
            candidate_successes=(True, False),
            manifest_overrides={"min_success_delta": 0.5},
        )
        completed = self._run()
        self.assertEqual(completed.returncode, 1, completed.stderr)
        report = self._load_report()
        self.assertFalse(report["criteria"]["success_delta_strictly_above_minimum"])


    def test_decimal_threshold_equality_is_rejected(self) -> None:
        self._prepare(manifest_overrides={"min_success_delta": 0.1})
        manifest = self._manifest(min_success_delta=0.1)
        manifest["cases"] = [
            {"id": "train-1", "split": "train"},
            {"id": "holdout-1", "split": "holdout"},
        ] + [{"id": f"validation-{i}", "split": "validation"} for i in range(10)]
        self._write_json(self.manifest_path, manifest)
        for path, successes in ((self.baseline_path, 3), (self.candidate_path, 4)):
            result = json.loads(path.read_text())
            template = result["records"][0]
            result["records"] = [dict(template, case_id=f"validation-{i}", success=i < successes)
                                 for i in range(10)]
            self._write_json(path, result)
        completed = self._run()
        self.assertEqual(completed.returncode, 1, completed.stderr)
        report = self._load_report()
        self.assertEqual(report["success_rate"]["delta"], 0.1)
        self.assertFalse(report["criteria"]["success_delta_strictly_above_minimum"])

    def test_aggregate_duration_overflow_is_invalid_without_report(self) -> None:
        self._prepare()
        candidate = json.loads(self.candidate_path.read_text())
        for record in candidate["records"]:
            record["duration_seconds"] = 1e308
        self._write_json(self.candidate_path, candidate)
        completed = self._run()
        self.assertEqual(completed.returncode, 2, completed.stderr)
        self.assertFalse(self.output_path.exists())

    def test_empty_metadata_is_invalid(self) -> None:
        for metadata in ("", False, [], {}):
            with self.subTest(metadata=metadata):
                self._prepare(candidate_overrides={"environment": metadata})
                completed = self._run()
                self.assertEqual(completed.returncode, 2, completed.stderr)
                self.assertFalse(self.output_path.exists())

    def test_huge_duration_is_invalid_without_traceback(self) -> None:
        self._prepare()
        candidate = json.loads(self.candidate_path.read_text())
        candidate["records"][0]["duration_seconds"] = 10 ** 400
        self._write_json(self.candidate_path, candidate)
        completed = self._run()
        self.assertEqual(completed.returncode, 2, completed.stderr)
        self.assertNotIn("Traceback", completed.stderr)
        self.assertFalse(self.output_path.exists())

    def test_relabelled_identical_skill_content_is_invalid(self) -> None:
        self._prepare()
        for path in (self.baseline_path, self.candidate_path):
            result = json.loads(path.read_text())
            result["provenance"] = {"skill_sha256": "a" * 64}
            self._write_json(path, result)
        completed = self._run()
        self.assertEqual(completed.returncode, 2, completed.stderr)
        self.assertFalse(self.output_path.exists())

    def test_unknown_critical_error_assessment_is_invalid(self) -> None:
        self._prepare()
        result = json.loads(self.candidate_path.read_text())
        result["records"][0]["critical_errors"] = None
        self._write_json(self.candidate_path, result)
        completed = self._run()
        self.assertEqual(completed.returncode, 2, completed.stderr)
        self.assertFalse(self.output_path.exists())


if __name__ == "__main__":
    unittest.main()
