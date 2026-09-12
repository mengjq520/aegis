import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]


class UnifiedDevWorkitemSkillTest(unittest.TestCase):
    def read(self, relative_path: str) -> str:
        return (ROOT / relative_path).read_text(encoding="utf-8")

    def test_legacy_skill_packages_are_removed(self):
        harness = self.read("skills/scripts/aegis_harness.py")
        for name in ("dev-inbox", "dev-clarify", "dev-backfill"):
            self.assertFalse((ROOT / "skills" / name).exists(), name)
            self.assertIn(f'"{name}"', harness, name)

    def test_unified_skill_contains_all_modes_and_assets(self):
        skill = self.read("skills/dev-workitem/SKILL.md")
        for mode in ("inbox", "detail", "plan", "workitem", "backfill"):
            self.assertIn(f"`{mode}`", skill)

        expected_assets = (
            "references/inbox.md",
            "references/detail-plan.md",
            "references/workitem.md",
            "references/backfill.md",
            "scripts/fetch_todo.py",
            "scripts/render_todo_plan.py",
            "scripts/resolve_products.py",
            "template/todo-output.tmpl",
            "template/task-plan.md",
            "template/self-test.txt",
        )
        for relative_path in expected_assets:
            self.assertTrue(
                (ROOT / "skills" / "dev-workitem" / relative_path).is_file(),
                relative_path,
            )

    def test_skill_package_excludes_maintainer_eval_assets(self):
        skill_dir = ROOT / "skills" / "dev-workitem"
        self.assertFalse((skill_dir / "eval").exists())
        self.assertFalse((skill_dir / "evals").exists())

    def test_manifest_registers_only_unified_core_skill(self):
        manifest = json.loads(self.read("skills/install-manifest.json"))
        self.assertIn("dev-workitem", manifest["core"])
        registered = {
            name
            for tier in ("core", "optional", "extension")
            for name in manifest[tier]
        }
        self.assertTrue(
            {"dev-inbox", "dev-clarify", "dev-backfill"}.isdisjoint(registered)
        )

    def test_entries_and_workflows_call_explicit_modes(self):
        expected = {
            "commands/do-today.md": "mode=inbox",
            "commands/dev-hub.md": "mode=",
            "workflows/do-task.yml": "mode=plan",
            "workflows/design-task.yml": "mode=workitem",
            "workflows/policies/delivery.yml": "mode=backfill",
            "workflows/hotfix.yml": "mode=backfill",
        }
        for relative_path, marker in expected.items():
            self.assertIn(marker, self.read(relative_path), relative_path)

    def test_active_contracts_do_not_reference_legacy_skills(self):
        paths = (
            "AEGIS.md",
            "skills/README.md",
            "commands/do-today.md",
            "commands/dev-hub.md",
            "commands/design-task.md",
            "commands/do-task.md",
            "workflows/README.md",
            "workflows/design-task.yml",
            "workflows/do-task.yml",
            "workflows/hotfix.yml",
            "workflows/policies/delivery.yml",
            "rules/common/api.md",
            "rules/common/git-convention.md",
            "hooks/session.sh",
        )
        for relative_path in paths:
            text = self.read(relative_path)
            for legacy_name in ("dev-inbox", "dev-clarify", "dev-backfill"):
                self.assertNotIn(legacy_name, text, f"{relative_path}: {legacy_name}")


if __name__ == "__main__":
    unittest.main()
