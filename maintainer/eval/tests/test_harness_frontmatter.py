"""Metadata parsing must accept YAML chomping markers without hiding omissions."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location('aegis_harness_metadata', ROOT / 'skills/scripts/aegis_harness.py')
harness = importlib.util.module_from_spec(spec)
spec.loader.exec_module(harness)


class FrontmatterTests(unittest.TestCase):
    def test_block_scalar_chomping_markers(self):
        for marker in ('>', '>-', '>+', '|', '|-', '|+'):
            with self.subTest(marker=marker):
                fm = f'name: sample\ndescription: {marker}\n  first description line\n  second description line\nversion: 1.0.0\n'
                self.assertEqual(harness.fm_scalar(fm, 'description'), 'first description line second description line')
                self.assertEqual(harness.fm_scalar(fm, 'version'), '1.0.0')

    def test_inline_scalar_unchanged(self):
        self.assertEqual(harness.fm_scalar('description: "literal description"', 'description'), 'literal description')

    def test_empty_block_is_not_valid_description(self):
        self.assertEqual(harness.fm_scalar('description: >-\nversion: 1.0.0', 'description'), '')

    def test_missing_contract_still_fails(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            skill = root / 'skills/sample'
            skill.mkdir(parents=True)
            (skill / 'SKILL.md').write_text('---\nname: sample\ndescription: >-\n  A description long enough for the contract check.\n---\n# sample\n')
            errors, warnings = [], []
            harness.check_skills(root, {'extension': ['sample']}, errors, warnings)
            self.assertTrue(any('responsibility' in error for error in errors))
            self.assertTrue(any('outputs' in error for error in errors))
            self.assertFalse(any('description shorter' in warning for warning in warnings))

    def test_unregistered_skill_must_disable_model_invocation(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            skill = root / 'skills' / 'platform-node'
            skill.mkdir(parents=True)
            body = '---\nname: platform-node\ndescription: Platform node loaded by flow executor only.\n---\n# platform-node\n'
            (skill / 'SKILL.md').write_text(body)
            errors, warnings = [], []
            harness.check_skills(root, {'extension': []}, errors, warnings)
            self.assertTrue(any('disable-model-invocation' in error for error in errors))

            (skill / 'SKILL.md').write_text(
                '---\ndisable-model-invocation: true\nname: platform-node\n'
                'description: Platform node loaded by flow executor only.\n---\n# platform-node\n'
            )
            errors, warnings = [], []
            harness.check_skills(root, {'extension': []}, errors, warnings)
            self.assertFalse(errors)


if __name__ == '__main__':
    unittest.main()
