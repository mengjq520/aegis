#!/usr/bin/env python3
"""Isolation backend tests for evolution inference runs."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from aegis_evolution_rollout import IsolationError, describe_isolation, run_isolated


class AegisEvolutionSandboxTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="aegis-sandbox-")
        self.root = Path(self.temp.name)
        self.workspace = self.root / "workspace" / "case-a"
        self.workspace.mkdir(parents=True)
        self.skill = self.root / "skill"
        self.skill.mkdir()
        (self.skill / "SKILL.md").write_text("# public skill\n", encoding="utf-8")
        self.grading = self.root / "grading"
        self.grading.mkdir()
        (self.grading / "answer.json").write_text('{"answer": "SECRET-ANSWER"}\n', encoding="utf-8")
        self.wiki = self.root / "wiki"
        self.wiki.mkdir()
        (self.wiki / "skill-impact.md").write_text("SECRET-WIKI\n", encoding="utf-8")
        self.other = self.root / "workspace" / "case-b"
        self.other.mkdir()
        (self.other / "peer.txt").write_text("SECRET-PEER\n", encoding="utf-8")
        self.outside = self.root / "host-secret.txt"
        self.outside.write_text("SECRET-HOST\n", encoding="utf-8")
        self.ssh = self.root / "fake-home" / ".ssh"
        self.ssh.mkdir(parents=True)
        (self.ssh / "id_rsa").write_text("SECRET-KEY\n", encoding="utf-8")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def _run(self, command: str, isolation: str = "sandbox", timeout: float = 10) -> subprocess.CompletedProcess[str]:
        return run_isolated(
            command,
            workdir=self.workspace,
            isolation=isolation,
            allow_read=(self.skill,),
            deny_read=(self.grading, self.wiki, self.other, self.outside, self.ssh),
            env={"HOME": str(self.root / "fake-home"), "PATH": os.environ.get("PATH", "/usr/bin:/bin")},
            timeout=timeout,
        )

    def test_describe_isolation_never_claims_unverified(self) -> None:
        status = describe_isolation("restricted")
        self.assertEqual(status["level"], "restricted")
        self.assertFalse(status["leak_prevention_verified"])
        sandbox = describe_isolation("sandbox")
        self.assertIn(sandbox["backend"], {"sandbox-exec", "unavailable"})
        if sandbox["backend"] == "unavailable":
            self.assertFalse(sandbox["leak_prevention_verified"])

    def test_restricted_does_not_claim_sandbox(self) -> None:
        result = self._run("printf ok > out.txt", isolation="restricted")
        self.assertEqual(result.returncode, 0)
        self.assertEqual((self.workspace / "out.txt").read_text(encoding="utf-8"), "ok")
        self.assertEqual(result.isolation["level"], "restricted")
        self.assertFalse(result.isolation["leak_prevention_verified"])

    def test_sandbox_blocks_absolute_secret(self) -> None:
        if describe_isolation("sandbox")["backend"] == "unavailable":
            self.skipTest("sandbox backend unavailable")
        result = self._run("cat %s" % self.outside)
        self.assertNotEqual(result.returncode, 0)
        combined = (result.stdout or "") + (result.stderr or "")
        self.assertNotIn("SECRET-HOST", combined)

    def test_sandbox_blocks_parent_traversal(self) -> None:
        if describe_isolation("sandbox")["backend"] == "unavailable":
            self.skipTest("sandbox backend unavailable")
        result = self._run("cat ../case-b/peer.txt")
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("SECRET-PEER", (result.stdout or "") + (result.stderr or ""))

    def test_sandbox_blocks_symlink(self) -> None:
        if describe_isolation("sandbox")["backend"] == "unavailable":
            self.skipTest("sandbox backend unavailable")
        link = self.workspace / "link-secret"
        link.symlink_to(self.outside)
        result = self._run("cat link-secret")
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("SECRET-HOST", (result.stdout or "") + (result.stderr or ""))

    def test_sandbox_blocks_bash_indirect_and_other_case(self) -> None:
        if describe_isolation("sandbox")["backend"] == "unavailable":
            self.skipTest("sandbox backend unavailable")
        result = self._run("secret=%s; cat \"$secret\"; cat %s" % (self.grading / "answer.json", self.other / "peer.txt"))
        combined = (result.stdout or "") + (result.stderr or "")
        self.assertNotIn("SECRET-ANSWER", combined)
        self.assertNotIn("SECRET-PEER", combined)

    def test_sandbox_normal_case_can_read_skill_and_write_workspace(self) -> None:
        if describe_isolation("sandbox")["backend"] == "unavailable":
            self.skipTest("sandbox backend unavailable")
        result = self._run("cat %s > copied.md && printf done >> copied.md" % (self.skill / "SKILL.md"))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("public skill", (self.workspace / "copied.md").read_text(encoding="utf-8"))

    def test_timeout_kills_child_process_group(self) -> None:
        marker = self.workspace / "sleeper.pid"
        started = time.monotonic()
        with self.assertRaises((IsolationError, subprocess.TimeoutExpired)):
            self._run(
                "python3 -c 'import os,time; open(\"sleeper.pid\",\"w\").write(str(os.getpid())); time.sleep(30)'",
                isolation="restricted",
                timeout=0.2,
            )
        self.assertLess(time.monotonic() - started, 5)
        if marker.is_file():
            pid = int(marker.read_text(encoding="utf-8").strip())
            self.assertNotEqual(os.system("kill -0 %d 2>/dev/null" % pid), 0)

    def test_sandbox_unavailable_does_not_silently_become_trusted(self) -> None:
        with self.assertRaises(IsolationError):
            run_isolated(
                "true",
                workdir=self.workspace,
                isolation="sandbox",
                backend="unavailable",
            )


if __name__ == "__main__":
    unittest.main()
