"""Regression checks for the task's fixed design directory and safe reuse."""
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
SCRIPT = REPO / 'skills/dev-design/scripts/design_output_path.py'
spec = importlib.util.spec_from_file_location('design_output_path', SCRIPT)
paths = importlib.util.module_from_spec(spec)
spec.loader.exec_module(paths)


class DesignPathsTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.project = Path(self.temp.name).resolve()
        self.task = 'T202611062058'
        self.title = '华福托管私募新规抽数问题'
        self.kind = '架构设计'
        self.directory = self.project / 'design' / f'{self.task}-{self.title}-{self.kind}'
        self.document = self.directory / f'{self.title}-{self.kind}.md'

    def result(self, **kwargs):
        return paths.output_paths(self.project, kwargs.get('task', self.task),
                                  kwargs.get('kind', self.kind), kwargs.get('title', self.title))

    def cli(self, *flags, title=None):
        proc = subprocess.run([sys.executable, str(SCRIPT), '--project-dir', str(self.project),
                               '--task-no', self.task, '--design-type', self.kind,
                               '--requirement-title', title or self.title, *flags],
                              text=True, capture_output=True)
        return proc.returncode, json.loads(proc.stdout)

    def test_exact_requested_names_and_pure_resolution(self):
        result = self.result()
        self.assertTrue(result['ok'])
        self.assertEqual(result['directory'], str(self.directory))
        self.assertEqual(result['main_doc'], str(self.document))
        self.assertEqual(result['word_doc'], str(self.document.with_suffix('.docx')))
        self.assertEqual(result['diagrams_dir'], str(self.directory / 'diagrams'))
        self.assertFalse((self.project / 'design').exists())

    def test_apply_and_repeat_preserve_existing_files(self):
        self.assertEqual(self.cli('--apply')[0], 0)
        self.assertTrue((self.directory / 'diagrams').is_dir())
        self.assertFalse(self.document.exists())
        self.document.write_text('已有设计')
        self.document.with_suffix('.docx').write_bytes(b'existing Word')
        code, result = self.cli('--apply')
        self.assertEqual(code, 0)
        self.assertEqual(result['action'], 'update')
        self.assertEqual(self.document.read_text(), '已有设计')
        self.assertEqual(self.document.with_suffix('.docx').read_bytes(), b'existing Word')
        self.assertEqual(len(list((self.project / 'design').iterdir())), 1)

    def test_changed_requirement_name_does_not_create_second_directory(self):
        self.directory.mkdir(parents=True)
        code, result = self.cli('--apply', title='需求名称已调整')
        self.assertNotEqual(code, 0)
        self.assertTrue(result['conflict'])
        self.assertEqual(list((self.project / 'design').iterdir()), [self.directory])

    def test_other_design_type_for_same_task_is_conflict(self):
        self.directory.mkdir(parents=True)
        result = self.result(kind='详细设计')
        self.assertFalse(result['ok'])
        self.assertEqual(result['candidates'], [str(self.directory)])

    def test_two_existing_directories_are_reported(self):
        self.directory.mkdir(parents=True)
        other = self.directory.with_name(f'{self.task}-旧需求-详细设计')
        other.mkdir()
        result = self.result()
        self.assertFalse(result['ok'])
        self.assertEqual(set(result['candidates']), {str(self.directory), str(other)})

    def test_legacy_directory_blocks_new_copy(self):
        old = self.project / 'docs/design' / f'{self.task}-{self.kind}'
        old.mkdir(parents=True)
        code, result = self.cli('--apply')
        self.assertNotEqual(code, 0)
        self.assertIn(str(old), result['candidates'])
        self.assertFalse((self.project / 'design').exists())

    def test_wrong_markdown_or_word_name_is_conflict(self):
        for suffix in ('.md', '.docx'):
            with self.subTest(suffix=suffix):
                self.directory.mkdir(parents=True, exist_ok=True)
                wrong = self.directory / f'错误文件名{suffix}'
                wrong.write_text('旧文件')
                self.assertFalse(self.result()['ok'])
                wrong.unlink()

    def test_root_diagram_is_reported_without_moving_it(self):
        self.directory.mkdir(parents=True)
        misplaced = self.directory / '系统架构图.png'
        misplaced.write_bytes(b'image')
        code, result = self.cli('--apply')
        self.assertNotEqual(code, 0)
        self.assertIn(str(misplaced), result['conflicting_files'])
        self.assertTrue(misplaced.exists())
        self.assertFalse((self.directory / 'diagrams').exists())

    def test_diagrams_and_refs_with_spaces_are_valid(self):
        diagrams = self.directory / 'diagrams'
        diagrams.mkdir(parents=True)
        for name in ('系统 架构图.png', '系统架构图.drawio'):
            (diagrams / name).write_text('fixture')
        self.document.write_text('![图](<diagrams/系统 架构图.png>)\n[源文件](diagrams/系统架构图.drawio)')
        code, result = self.cli('--check-refs')
        self.assertEqual(code, 0)
        self.assertEqual(len(result['diagram_check']['refs']), 2)

    def test_missing_and_outside_diagram_refs_fail(self):
        (self.directory / 'diagrams').mkdir(parents=True)
        outside = self.project / 'outside.png'
        outside.write_bytes(b'image')
        self.document.write_text('![缺图](diagrams/missing.png)\n![越界](../../outside.png)')
        result = paths.check_diagram_refs(self.document)
        self.assertFalse(result['ok'])
        self.assertIn('diagrams/missing.png', result['missing'])
        self.assertIn('../../outside.png', result['outside_diagrams'])

    def test_symlink_outside_diagrams_is_not_valid_local_reference(self):
        diagrams = self.directory / 'diagrams'
        diagrams.mkdir(parents=True)
        outside = self.project / 'outside.png'
        outside.write_bytes(b'image')
        (diagrams / 'escape.png').symlink_to(outside)
        self.document.write_text('![图](diagrams/escape.png)')
        self.assertEqual(paths.check_diagram_refs(self.document)['outside_diagrams'], ['diagrams/escape.png'])

    def test_check_refs_does_not_create_missing_design(self):
        code, result = self.cli('--apply', '--check-refs')
        self.assertNotEqual(code, 0)
        self.assertFalse(result['ok'])
        self.assertFalse(self.directory.exists())

    def test_invalid_task_and_empty_requirement_are_rejected(self):
        for task in ('', '.', '..', '../escape', 'T/1', 'T1\n', ' T1'):
            with self.subTest(task=task), self.assertRaises(ValueError):
                self.result(task=task)
        for title in ('', ' /:*?<>| ', '..'):
            with self.subTest(title=title), self.assertRaises(ValueError):
                self.result(title=title)
        self.assertFalse((self.project / 'design').exists())

    def test_name_normalization_and_type_alias_are_consistent(self):
        result = self.result(title='【架构设计】华福托管私募新规抽数问题', kind='ARCHITECTURE')
        self.assertEqual(result['directory'], str(self.directory))
        self.assertEqual(result['main_doc'], str(self.document))

    def test_different_task_does_not_block_creation(self):
        other = self.directory.with_name(f'{self.task}9-{self.title}-{self.kind}')
        other.mkdir(parents=True)
        self.assertTrue(self.result()['ok'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
