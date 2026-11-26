#!/usr/bin/env python3
"""Observable hook decisions, using isolated repos; never execute tested commands."""
import json
import os
import shutil
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
HOOK = ROOT / 'hooks/pre-tool.sh'


class DeveloperSafetyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name).resolve()
        subprocess.run(['git', 'init', '-q', str(self.repo)], check=True)
        self.runs = self.repo / '.aegis/runs'
        self.runs.mkdir(parents=True)
        (self.repo / '.gitignore').write_text('build/\ntarget/\n__pycache__/\n.pytest_cache/\n')
        self.env = {**os.environ, 'CLAUDE_PROJECT_DIR': str(self.repo), 'AEGIS_RUNS_DIR': str(self.runs)}
        for key in ('AEGIS_TASK_ID', 'AEGIS_EVOLUTION_ID', 'AEGIS_ITERATION', 'AEGIS_CASE_ID', 'CLAUDE_HOOK_INPUT'):
            self.env.pop(key, None)

    def call(self, tool, args, leaf=None):
        p = subprocess.run(['bash', str(HOOK), *([leaf] if leaf else [])], input=json.dumps({'tool_name': tool, 'tool_input': args}), text=True, capture_output=True, cwd=self.repo, env=self.env)
        return p.returncode != 0 or '"permissionDecision":"deny"' in p.stdout

    def edit(self, file, **kwargs):
        return self.call('Edit', {'file_path': str(self.repo / file), **kwargs})

    def record(self, text='| 任务状态 | EXECUTING |\n'):
        (self.runs / 'T-test.md').write_text(text)
        (self.runs / '.active-task').write_text('T-test\n')

    def test_plain_edits_need_no_forms(self):
        for file in ('src/main/java/Foo.java','src/test/java/FooTest.java','src/auth/Foo.java','db/migration/V1.sql','.env.test','README.md'):
            with self.subTest(file=file): self.assertFalse(self.edit(file))

    def test_old_pending_record_does_not_block_edit(self):
        self.record('| 任务状态 | EXECUTING |\n- 用户确认计划 | pending\n- Pattern 选用确认 | pending\n')
        self.assertFalse(self.edit('src/Foo.java'))

    def test_multiple_records_do_not_block_edit(self):
        self.record()
        (self.runs / 'T-other.md').write_text('| 任务状态 | EXECUTING |\n')
        (self.runs / '.active-task').unlink()
        self.assertFalse(self.edit('src/Foo.java'))

    def test_production_and_keys_remain_protected(self):
        for file in ('.env','.env.production','application-prod.yml','secret.pem','secret.key'):
            with self.subTest(file=file): self.assertTrue(self.edit(file))

    def test_explicit_high_risk_record_allows_protected_edit(self):
        self.record('| 任务状态 | EXECUTING |\n- 高风险已确认 | done\n')
        self.assertFalse(self.edit('application-prod.yml'))

    def test_raw_trace_cannot_be_edited(self):
        self.assertTrue(self.edit('.aegis/runs/raw/T-test/trace.jsonl'))

    def test_wiki_read_allowed_with_active_task(self):
        self.record()
        for tool in ('Read','Grep','Glob'):
            with self.subTest(tool=tool): self.assertFalse(self.call(tool,{'file_path':str(self.repo/'.aegis/wiki/index.md')}))

    def test_eval_wiki_and_grading_still_isolated(self):
        self.env['AEGIS_EVOLUTION_ID']='eval-001'
        for file in ('.aegis/wiki/index.md','_grading/answers.json'):
            self.assertTrue(self.call('Read',{'file_path':str(self.repo/file)}))

    def test_failed_or_completed_record_can_be_written_without_learning(self):
        for status in ('FAILED','COMPLETED'):
            self.assertFalse(self.call('Write',{'file_path':str(self.runs/'T-new.md'),'content':f'| 任务状态 | {status} |'}))

    def test_direct_commit_not_blocked_by_script_choice(self):
        self.assertFalse(self.call('Bash',{'command':'git commit -m local'},'pre-tool-bash-guard'))

    def test_commit_ignores_delivery_forms(self):
        self.record('| 任务状态 | EXECUTING |\n| p0_count | 0 |\n- 用户确认计划 | pending\n- 回填任务单 | pending\n')
        self.assertFalse(self.call('Bash',{'command':'git commit -m local'}))

    def test_p0_commit_denies_and_release_allows(self):
        self.record('| 任务状态 | EXECUTING |\n| p0_count | 1 |\n')
        self.assertTrue(self.call('Bash',{'command':'git commit -m local'}))
        self.record('| 任务状态 | EXECUTING |\n| p0_count | 1 |\n- P0已确认放行 | done\n')
        self.assertFalse(self.call('Bash',{'command':'git commit -m local'}))

    def test_review_p0_cannot_be_hidden_by_zero_metric(self):
        self.record('| 任务状态 | EXECUTING |\n| p0_count | 0 |\n## 审查记录\n| P0 | SQL injection | open |\n')
        self.assertTrue(self.call('Bash',{'command':'git commit -m local'}))

    def test_dangerous_commands_still_block(self):
        for cmd in ('git push --force origin feature','git push origin main','git reset --hard','git clean -fd','git commit --no-verify -m x',"psql -c 'DROP TABLE t'","mysql -e 'DELETE FROM t'"):
            with self.subTest(cmd=cmd): self.assertTrue(self.call('Bash',{'command':cmd}))

    def test_safe_commands_allow(self):
        for cmd in ('git status','git diff','npm test','mvn test',"psql -c 'SELECT 1'"):
            with self.subTest(cmd=cmd): self.assertFalse(self.call('Bash',{'command':cmd}))

    def test_ignored_generated_cleanup_allows_without_deleting(self):
        for name in ('build','module/target','__pycache__'):
            d=self.repo/name;d.mkdir(parents=True)
            (d/'output').write_text('keep')
            self.assertFalse(self.call('Bash',{'command':f'rm -rf {name}'}))
            self.assertTrue((d/'output').exists())

    def test_source_root_external_mixed_and_shell_cleanup_deny(self):
        (self.repo/'build').mkdir()
        for cmd in ('rm -rf src','rm -rf .','rm -rf /','rm -rf /tmp/build','rm -rf build src','rm -rf build && echo x','rm -rf build/*','rm -rf ../build','rm -rf $(pwd)/build'):
            with self.subTest(cmd=cmd): self.assertTrue(self.call('Bash',{'command':cmd}))

    def test_tracked_build_source_denies(self):
        p=self.repo/'build/source.txt';p.parent.mkdir();p.write_text('source')
        subprocess.run(['git','add','-f','build/source.txt'],cwd=self.repo,check=True)
        self.assertTrue(self.call('Bash',{'command':'rm -rf build'}))

    def test_unignored_output_denies(self):
        (self.repo/'.gitignore').write_text('')
        (self.repo/'build').mkdir()
        self.assertTrue(self.call('Bash',{'command':'rm -rf build'}))

    def test_symlink_and_nested_repo_deny(self):
        (self.repo/'build').symlink_to(self.runs,target_is_directory=True)
        self.assertTrue(self.call('Bash',{'command':'rm -rf build'}))
        (self.repo/'build').unlink();(self.repo/'build/.git').mkdir(parents=True)
        self.assertTrue(self.call('Bash',{'command':'rm -rf build'}))

    def test_relative_production_path_protected(self):
        self.assertTrue(self.call('Edit', {'file_path': '.env'}))

    def prepare_deployed_verifier(self):
        target = self.repo / '.claude/workflows/scripts'
        target.mkdir(parents=True)
        shutil.copy2(ROOT / 'workflows/scripts/aegis_verify_exec.py', target / 'aegis_verify_exec.py')
        (self.repo / 'pom.xml').write_text('<project/>')
        (self.repo / 'Foo.java').write_text('class Foo {}')
        subprocess.run(['git','add','Foo.java','pom.xml'], cwd=self.repo,check=True)
        runner = self.repo / 'verify.sh'
        runner.write_text('#!/bin/sh\necho "$*" >> calls.log\nif [ -f fail ]; then exit 1; fi\n')
        runner.chmod(0o755)
        self.env['AEGIS_MVN'] = str(runner)
        self.env.pop('AEGIS_VERIFY_EXEC', None)

    def test_deployed_hook_checks_build_without_task_forms(self):
        self.prepare_deployed_verifier()
        self.assertFalse(self.call('Bash', {'command': 'git commit -m local'}))
        self.assertEqual(len((self.repo/'calls.log').read_text().splitlines()),2)
        self.assertTrue((self.repo/'.git/aegis/local-verification.md').exists())

    def test_deployed_hook_still_blocks_failed_build(self):
        self.prepare_deployed_verifier()
        (self.repo/'fail').touch()
        self.assertTrue(self.call('Bash', {'command': 'git commit -m local'}))



if __name__ == '__main__':
    unittest.main(verbosity=2)
