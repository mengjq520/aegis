#!/usr/bin/env python3
"""CLI tests for the recoverable capability adoption transaction."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any, Dict, List, Optional


ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "workflows" / "scripts" / "aegis-capability-adopt.py"

LEDGER_HEADER = """# Skill Impact Ledger

| date | proposal | target | outcome | reason | diff_summary |
| ---- | -------- | ------ | ------- | ------ | ------------ |
"""


class AegisCapabilityAdoptCliTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory(prefix="aegis-adopt-")
        self.work = Path(self.temp_dir.name)
        self.repo = self.work / "repo"
        self.eval_dir = self.repo / ".aegis" / "runs" / "evaluations" / "proposal-001"
        self.tx_dir = self.eval_dir / "tx"
        self.candidate_dir = self.eval_dir / "candidate"
        self.target = Path("skills/demo-skill/SKILL.md")
        self.manifest = Path("skills/install-manifest.json")
        self.wiki = Path(".aegis/wiki/skill-impact.md")
        self._init_repo()

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def _init_repo(self) -> None:
        skill = self.repo / self.target
        skill.parent.mkdir(parents=True)
        skill.write_text("# baseline skill\nstep: old\n", encoding="utf-8")
        (self.repo / self.manifest).parent.mkdir(parents=True, exist_ok=True)
        (self.repo / self.manifest).write_text(
            json.dumps({"version": 3, "core": ["demo-skill"], "optional": [], "extension": []}, indent=2)
            + "\n",
            encoding="utf-8",
        )
        wiki = self.repo / self.wiki
        wiki.parent.mkdir(parents=True)
        wiki.write_text(LEDGER_HEADER, encoding="utf-8")
        preexisting = self.repo / "skills" / "demo-skill" / "notes.md"
        preexisting.write_text("keep me\n", encoding="utf-8")
        self.candidate_dir.mkdir(parents=True)
        (self.candidate_dir / "SKILL.md").write_text("# candidate skill\nstep: new\n", encoding="utf-8")
        (self.candidate_dir / "install-manifest.json").write_text(
            json.dumps({"version": 3, "core": ["demo-skill"], "optional": ["extra"], "extension": []}, indent=2)
            + "\n",
            encoding="utf-8",
        )

    def _write_json(self, path: Path, value: Any) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def _tree_sha256(self, root: Path) -> str:
        digest = hashlib.sha256()
        for path in sorted(p for p in root.rglob("*") if p.is_file()):
            rel = path.relative_to(root).as_posix().encode("utf-8")
            digest.update(rel)
            digest.update(b"\0")
            digest.update(path.read_bytes())
            digest.update(b"\0")
        return digest.hexdigest()

    def _report(self, decision: str = "Accepted", **overrides: Any) -> Dict[str, Any]:
        value: Dict[str, Any] = {
            "schema_version": 1,
            "decision": decision,
            "verdict": "validation",
            "publication_authorized": False,
            "target": "demo-skill",
            "input_sha256": {
                "manifest": "a" * 64,
                "baseline": "b" * 64,
                "candidate": "c" * 64,
            },
            "skill_versions": {"baseline": "v1", "candidate": "v2"},
            "success_rate": {"delta": 1.0},
            "regression_count": 0,
            "critical_errors": {"candidate": 0},
        }
        value.update(overrides)
        return value

    def _adoption(self, candidate_sha256: str, decision: str = "adopt") -> Dict[str, Any]:
        return {
            "schema_version": 1,
            "proposal_id": "proposal-001",
            "decision": decision,
            "candidate_sha256": candidate_sha256,
            "adopted_by": "mengjq",
            "adopted_at": "2026-09-11T00:00:00+00:00",
            "note": "human adopt record",
        }

    def _run(self, args: List[str]) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=False,
        )

    def _prepare(self, extra: Optional[List[str]] = None) -> subprocess.CompletedProcess[str]:
        args = [
            "prepare",
            "--repo-root",
            str(self.repo),
            "--tx-dir",
            str(self.tx_dir),
            "--proposal-id",
            "proposal-001",
            "--target",
            str(self.target),
            "--candidate-dir",
            str(self.candidate_dir),
            "--allowed-path",
            str(self.target),
            "--allowed-path",
            str(self.manifest),
            "--wiki-impact",
            str(self.wiki),
            "--candidate-map",
            f"SKILL.md={self.target}",
            "--candidate-map",
            f"install-manifest.json={self.manifest}",
        ]
        if extra:
            args.extend(extra)
        return self._run(args)

    def test_script_exists_as_transaction_entry(self) -> None:
        self.assertTrue(SCRIPT.is_file(), "missing workflows/scripts/aegis-capability-adopt.py")

    def test_adopt_without_eval_and_human_record_is_rejected(self) -> None:
        prepared = self._prepare()
        self.assertEqual(prepared.returncode, 0, prepared.stderr)
        adopted = self._run(["adopt", "--tx-dir", str(self.tx_dir)])
        self.assertNotEqual(adopted.returncode, 0)
        self.assertFalse((self.repo / self.target).read_text(encoding="utf-8").startswith("# candidate"))
        status = json.loads(self._run(["status", "--tx-dir", str(self.tx_dir)]).stdout)
        self.assertNotEqual(status.get("state"), "adopted")

    def test_accepted_report_alone_does_not_publish(self) -> None:
        self.assertEqual(self._prepare().returncode, 0)
        report = self.eval_dir / "report.json"
        self._write_json(report, self._report())
        adopted = self._run(
            ["adopt", "--tx-dir", str(self.tx_dir), "--report", str(report)]
        )
        self.assertNotEqual(adopted.returncode, 0)
        self.assertIn("# baseline skill", (self.repo / self.target).read_text(encoding="utf-8"))

    def test_adopt_requires_matching_human_record_and_writes_once(self) -> None:
        self.assertEqual(self._prepare().returncode, 0)
        report = self.eval_dir / "report.json"
        adoption = self.eval_dir / "adoption.json"
        digest = self._tree_sha256(self.tx_dir / "candidate")
        self._write_json(report, self._report())
        self._write_json(adoption, self._adoption(digest))
        first = self._run(
            [
                "adopt",
                "--tx-dir",
                str(self.tx_dir),
                "--report",
                str(report),
                "--adoption",
                str(adoption),
            ]
        )
        self.assertEqual(first.returncode, 0, first.stderr + first.stdout)
        self.assertEqual((self.repo / self.target).read_text(encoding="utf-8"), "# candidate skill\nstep: new\n")
        ledger = (self.repo / self.wiki).read_text(encoding="utf-8")
        self.assertEqual(ledger.count("| Accepted |"), 1)
        second = self._run(
            [
                "adopt",
                "--tx-dir",
                str(self.tx_dir),
                "--report",
                str(report),
                "--adoption",
                str(adoption),
            ]
        )
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual((self.repo / self.wiki).read_text(encoding="utf-8").count("| Accepted |"), 1)

    def test_tampered_report_or_candidate_or_snapshot_is_rejected(self) -> None:
        self.assertEqual(self._prepare().returncode, 0)
        report = self.eval_dir / "report.json"
        adoption = self.eval_dir / "adoption.json"
        digest = self._tree_sha256(self.tx_dir / "candidate")
        self._write_json(report, self._report())
        self._write_json(adoption, self._adoption(digest))

        report.write_text(report.read_text(encoding="utf-8").replace("Accepted", "Accepted "), encoding="utf-8")
        tampered_report = self._run(
            ["adopt", "--tx-dir", str(self.tx_dir), "--report", str(report), "--adoption", str(adoption)]
        )
        self.assertNotEqual(tampered_report.returncode, 0)

        self._write_json(report, self._report())
        (self.tx_dir / "candidate" / "SKILL.md").write_text("# tampered\n", encoding="utf-8")
        tampered_candidate = self._run(
            ["adopt", "--tx-dir", str(self.tx_dir), "--report", str(report), "--adoption", str(adoption)]
        )
        self.assertNotEqual(tampered_candidate.returncode, 0)

        self.assertEqual(self._prepare(["--force"]).returncode, 0)
        digest = self._tree_sha256(self.tx_dir / "candidate")
        self._write_json(adoption, self._adoption(digest))
        snap = next((self.tx_dir / "snapshot" / "files").rglob("SKILL.md"))
        snap.write_text("# snapshot tampered\n", encoding="utf-8")
        tampered_snapshot = self._run(
            ["adopt", "--tx-dir", str(self.tx_dir), "--report", str(report), "--adoption", str(adoption)]
        )
        self.assertNotEqual(tampered_snapshot.returncode, 0)

    def test_stale_human_approval_fails_after_candidate_change(self) -> None:
        self.assertEqual(self._prepare().returncode, 0)
        old_digest = self._tree_sha256(self.tx_dir / "candidate")
        report = self.eval_dir / "report.json"
        adoption = self.eval_dir / "adoption.json"
        self._write_json(report, self._report())
        self._write_json(adoption, self._adoption(old_digest))
        (self.candidate_dir / "SKILL.md").write_text("# candidate skill\nstep: changed\n", encoding="utf-8")
        self.assertEqual(self._prepare(["--force"]).returncode, 0)
        result = self._run(
            ["adopt", "--tx-dir", str(self.tx_dir), "--report", str(report), "--adoption", str(adoption)]
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("approval", result.stderr.lower() + result.stdout.lower())

    def test_interrupt_then_recover_is_consistent(self) -> None:
        self.assertEqual(self._prepare().returncode, 0)
        report = self.eval_dir / "report.json"
        adoption = self.eval_dir / "adoption.json"
        digest = self._tree_sha256(self.tx_dir / "candidate")
        self._write_json(report, self._report())
        self._write_json(adoption, self._adoption(digest))
        tx = json.loads((self.tx_dir / "transaction.json").read_text(encoding="utf-8"))
        tx["state"] = "adopting"
        (self.tx_dir / "transaction.json").write_text(json.dumps(tx, indent=2) + "\n", encoding="utf-8")
        (self.repo / self.target).write_text("# half-written\n", encoding="utf-8")
        journal = self.tx_dir / "journal.jsonl"
        journal.write_text(
            json.dumps({"op": "write", "path": str(self.target), "status": "started"}) + "\n",
            encoding="utf-8",
        )
        recovered = self._run(["recover", "--tx-dir", str(self.tx_dir)])
        self.assertEqual(recovered.returncode, 0, recovered.stderr)
        text = (self.repo / self.target).read_text(encoding="utf-8")
        self.assertIn(text, {"# baseline skill\nstep: old\n", "# candidate skill\nstep: new\n"})
        status = json.loads(self._run(["status", "--tx-dir", str(self.tx_dir)]).stdout)
        self.assertIn(status["state"], {"prepared", "adopted", "recovered"})

    def test_rollback_preserves_preexisting_and_concurrent_edits(self) -> None:
        self.assertEqual(self._prepare().returncode, 0)
        notes = self.repo / "skills" / "demo-skill" / "notes.md"
        notes.write_text("user changed notes\n", encoding="utf-8")
        (self.repo / self.target).write_text("# concurrent edit\n", encoding="utf-8")
        rejected = self._run(["reject", "--tx-dir", str(self.tx_dir), "--reason", "user declined"])
        self.assertEqual(rejected.returncode, 0, rejected.stderr)
        self.assertEqual(notes.read_text(encoding="utf-8"), "user changed notes\n")
        self.assertEqual((self.repo / self.target).read_text(encoding="utf-8"), "# concurrent edit\n")
        status = json.loads(self._run(["status", "--tx-dir", str(self.tx_dir)]).stdout)
        self.assertIn(status["state"], {"rejected", "needs_human"})
        self.assertTrue((self.tx_dir / "candidate" / "SKILL.md").is_file())
        self.assertFalse((self.repo / "skills" / "demo-skill" / "SKILL.md").read_text(encoding="utf-8").startswith("# candidate"))

    def test_not_applicable_cannot_bypass_behavior_change(self) -> None:
        self.assertEqual(self._prepare().returncode, 0)
        exemption = self.eval_dir / "exemption.json"
        adoption = self.eval_dir / "adoption.json"
        digest = self._tree_sha256(self.tx_dir / "candidate")
        self._write_json(
            exemption,
            {
                "schema_version": 1,
                "kind": "not_applicable",
                "change_class": "behavior",
                "reason": "skip eval",
            },
        )
        self._write_json(adoption, self._adoption(digest))
        result = self._run(
            [
                "adopt",
                "--tx-dir",
                str(self.tx_dir),
                "--exemption",
                str(exemption),
                "--adoption",
                str(adoption),
            ]
        )
        self.assertNotEqual(result.returncode, 0)

    def test_rejected_candidate_stays_off_discovery_path(self) -> None:
        self.assertEqual(self._prepare().returncode, 0)
        self._run(["reject", "--tx-dir", str(self.tx_dir), "--reason", "eval rejected"])
        self.assertTrue(str(self.candidate_dir).endswith("candidate"))
        self.assertNotEqual(self.candidate_dir, self.repo / "skills" / "demo-skill")
        self.assertIn("evaluations", str(self.tx_dir))


if __name__ == "__main__":
    unittest.main()
