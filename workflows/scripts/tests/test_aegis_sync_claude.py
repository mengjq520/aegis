#!/usr/bin/env python3

import re
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]
SYNC = SCRIPTS / "aegis-sync-claude.sh"

REQUIRED_SYNC_SCRIPTS = (
    "aegis_trace.py",
    "aegis_evolution_rollout.py",
    "aegis-capability-adopt.py",
    "aegis-skill-eval.py",
    "aegis_evolution_sandbox.py",
    "aegis_wiki_compile.py",
    "aegis_skill_propose.py",
    "aegis_wikiskill_loop.py",
    "aegis_evolution_dataset.py",
)


class AegisSyncClaudeTests(unittest.TestCase):
    def test_apply_copies_evolution_scripts(self) -> None:
        text = SYNC.read_text(encoding="utf-8")
        listed = set(re.findall(r"aegis[-_][a-z0-9_-]+\.py", text))
        missing = [name for name in REQUIRED_SYNC_SCRIPTS if name not in listed]
        self.assertEqual(missing, [], "aegis-sync-claude.sh must copy %s" % missing)
        for name in REQUIRED_SYNC_SCRIPTS:
            self.assertTrue((SCRIPTS / name).is_file(), name)


if __name__ == "__main__":
    unittest.main()
