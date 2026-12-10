import importlib.util
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

HOOKS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HOOKS))

spec = importlib.util.spec_from_file_location(
    "block_direct_git_commit", HOOKS / "block-direct-git-commit.py"
)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
is_direct_git_commit = module.is_direct_git_commit


class GitCommitDetectionTests(unittest.TestCase):
    def test_blocks_direct_commit(self):
        cases = [
            "git commit -m test",
            "git -C /workspace/repo commit -m test",
            "git -c user.name=Bot commit -m test",
            "FOO=bar git commit -m test",
            "cd /workspace/repo && git commit -m test",
            'echo "$(git commit -m test)"',
            "command git commit -m test",
            "Set-Location C:\\\\repo; git -C C:\\\\repo commit -m test",
        ]
        for command in cases:
            with self.subTest(command=command):
                self.assertTrue(is_direct_git_commit(command))

    def test_does_not_block_other_commands_or_quoted_prose(self):
        cases = [
            "git status",
            "git log -1",
            "git diff --stat",
            'echo "git commit"',
            "echo git commit",
            "bash .claude/skills/git-commit/script/git-commit.sh",
            "python3 .claude/skills/git-commit/script/git-commit.py",
        ]
        for command in cases:
            with self.subTest(command=command):
                self.assertFalse(is_direct_git_commit(command))


class HookProtocolTests(unittest.TestCase):
    def run_hook(self, script, payload, env=None):
        return subprocess.run(
            [sys.executable, str(HOOKS / script)],
            input=payload,
            text=True,
            capture_output=True,
            encoding="utf-8",
            env=env,
            check=False,
        )

    def test_routing_hook_emits_official_user_prompt_context(self):
        result = self.run_hook(
            "aegis-routing.py",
            json.dumps({"hook_event_name": "UserPromptSubmit", "prompt": "分析投资监督架构"}),
        )
        self.assertEqual(result.returncode, 0)
        output = json.loads(result.stdout)
        self.assertEqual(output["hookSpecificOutput"]["hookEventName"], "UserPromptSubmit")
        self.assertIn("aegis-mode", output["hookSpecificOutput"]["additionalContext"])

    def test_routing_hook_ignores_other_events_and_opt_out(self):
        other = self.run_hook(
            "aegis-routing.py",
            json.dumps({"hook_event_name": "SessionStart"}),
        )
        self.assertEqual(other.stdout, "")
        env = dict(os.environ, AEGIS_SESSION_HOOK="off")
        disabled = self.run_hook(
            "aegis-routing.py",
            json.dumps({"hook_event_name": "UserPromptSubmit"}),
            env=env,
        )
        self.assertEqual(disabled.stdout, "")

    def test_commit_hook_returns_native_pre_tool_use_deny(self):
        result = self.run_hook(
            "block-direct-git-commit.py",
            json.dumps({"tool_name": "Bash", "tool_input": {"command": "git commit -m test"}}),
        )
        output = json.loads(result.stdout)
        decision = output["hookSpecificOutput"]
        self.assertEqual(decision["hookEventName"], "PreToolUse")
        self.assertEqual(decision["permissionDecision"], "deny")
        self.assertTrue(decision["permissionDecisionReason"])

    def test_commit_hook_is_silent_for_non_commit(self):
        result = self.run_hook(
            "block-direct-git-commit.py",
            json.dumps({"tool_name": "Bash", "tool_input": {"command": "git status"}}),
        )
        self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
