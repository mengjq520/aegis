#!/usr/bin/env python3
"""Exercise real linked worktrees with hooks still launched from the main tree."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[2]


class WorktreeIsolationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name).resolve()
        self.main = self.base/'main'
        self.child = self.base/'worker'
        self.main.mkdir()
        self.git(self.main,'init','-q')
        self.git(self.main,'config','user.email','fixture@example.invalid')
        self.git(self.main,'config','user.name','Worktree Fixture')
        (self.main/'Foo.java').write_text('class Foo {}')
        (self.main/'pom.xml').write_text('<project/>')
        (self.main/'.gitignore').write_text('.claude/\n.aegis/\ncalls.log\nverify.sh\n')
        self.git(self.main,'add','Foo.java','pom.xml','.gitignore')
        self.git(self.main,'commit','-qm','fixture')
        self.git(self.main,'worktree','add','-qb','worker',str(self.child))
        self.assets=self.main/'.claude'
        shutil.copytree(SOURCE/'hooks',self.assets/'hooks',ignore=shutil.ignore_patterns('__pycache__'))
        (self.assets/'workflows/scripts').mkdir(parents=True)
        for name in ('aegis_trace.py','aegis_verify_exec.py'):
            shutil.copy2(SOURCE/'workflows/scripts'/name,self.assets/'workflows/scripts'/name)
        self.main_runs=self.assets/'.aegis/runs'
        self.child_runs=self.child/'.aegis/runs'
        for runs in (self.main_runs,self.child_runs):
            runs.mkdir(parents=True)
            (runs/'T-local.md').write_text('| 任务状态 | EXECUTING |\n| p0_count | 0 |\n')
            (runs/'.active-task').write_text('T-local\n')
        (self.child/'src').mkdir()
        self.env={**os.environ,'CLAUDE_PROJECT_DIR':str(self.main)}
        for key in list(self.env):
            if key.startswith('AEGIS_') or key=='CLAUDE_HOOK_INPUT': self.env.pop(key,None)

    def git(self, root, *args):
        return subprocess.run(['git','-C',str(root),*args],capture_output=True,text=True,check=True)

    def hook(self, script, event, tool=None, args=None, cwd=True, extra=None, leaf=None):
        data={'hook_event_name':event}
        if tool:data.update(tool_name=tool,tool_input=args or {})
        if cwd:data['cwd']=str(self.child/'src')
        if extra:data.update(extra)
        return subprocess.run(['bash',str(self.assets/'hooks'/script),*([leaf] if leaf else [])],input=json.dumps(data),capture_output=True,text=True,cwd=self.main,env=self.env)

    def denied(self,p):return p.returncode!=0 or '"permissionDecision":"deny"' in p.stdout

    def trace(self,runs):
        p=runs/'raw/T-local/trace.jsonl'
        return [json.loads(line) for line in p.read_text().splitlines()] if p.exists() else []

    def test_p0_is_read_from_child_only(self):
        (self.main_runs/'T-local.md').write_text('| 任务状态 | EXECUTING |\n| p0_count | 1 |\n')
        p=self.hook('pre-tool.sh','PreToolUse','Bash',{'command':'git commit -m local'})
        self.assertFalse(self.denied(p),p.stdout+p.stderr)
        (self.child_runs/'T-local.md').write_text('| 任务状态 | EXECUTING |\n| p0_count | 1 |\n')
        self.assertTrue(self.denied(self.hook('pre-tool.sh','PreToolUse','Bash',{'command':'git commit -m local'})))

    def test_post_trace_goes_to_child(self):
        p=self.hook('post-tool.sh','PostToolUse','Read',{'file_path':str(self.child/'Foo.java')})
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(len(self.trace(self.child_runs)),1)
        self.assertEqual(self.trace(self.main_runs),[])

    def test_prompt_and_stop_trace_go_to_child(self):
        p=self.hook('user-prompt.sh','UserPromptSubmit',extra={'prompt':'worktree test'})
        self.assertEqual(p.returncode,0,p.stderr)
        transcript=self.child/'transcript.jsonl'
        transcript.write_text(json.dumps({'type':'assistant','uuid':'wt-assistant','message':{'role':'assistant','content':[{'type':'text','text':'done in child'}]}})+'\n')
        p=self.hook('stop.sh','Stop',extra={'transcript_path':str(transcript)})
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertGreaterEqual(len(self.trace(self.child_runs)),2)
        self.assertEqual(self.trace(self.main_runs),[])

    def test_inherited_main_runs_override_does_not_escape(self):
        self.env['AEGIS_RUNS_DIR']=str(self.main_runs)
        self.test_post_trace_goes_to_child()

    def test_local_runs_override_is_respected(self):
        custom=self.child/'local-runs';custom.mkdir()
        shutil.copy2(self.child_runs/'T-local.md',custom/'T-local.md')
        self.env['AEGIS_RUNS_DIR']=str(custom)
        self.hook('post-tool.sh','PostToolUse','Read',{'file_path':str(self.child/'Foo.java')})
        self.assertEqual(len(self.trace(custom)),1)
        self.assertEqual(self.trace(self.child_runs),[])

    def test_shared_framework_symlink_does_not_share_state(self):
        (self.child/'.claude').symlink_to(self.assets,target_is_directory=True)
        self.test_post_trace_goes_to_child()

    def test_invalid_cwd_never_falls_back_to_main(self):
        p=self.hook('post-tool.sh','PostToolUse','Read',extra={'cwd':str(self.base/'deleted')})
        self.assertNotEqual(p.returncode,0)
        self.assertEqual(self.trace(self.main_runs),[])

    def test_missing_cwd_preserves_legacy_main_context(self):
        p=self.hook('post-tool.sh','PostToolUse','Read',cwd=False)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(len(self.trace(self.main_runs)),1)
        self.assertEqual(self.trace(self.child_runs),[])

    def test_record_sync_does_not_change_main_pin(self):
        p=self.child_runs/'T-new.md';p.write_text('| 任务状态 | EXECUTING |\n')
        result=self.hook('post-tool.sh','PostToolUse','Write',{'file_path':str(p)})
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual((self.child_runs/'.active-task').read_text().strip(),'T-new')
        self.assertEqual((self.main_runs/'.active-task').read_text().strip(),'T-local')

    def test_build_executes_in_child(self):
        (self.child/'Foo.java').write_text('class Foo { int child; }')
        self.git(self.child,'add','Foo.java')
        runner=self.base/'verify.sh'
        runner.write_text('#!/bin/sh\npwd >> calls.log\n');runner.chmod(0o755)
        self.env['AEGIS_MVN']=str(runner)
        p=self.hook('pre-tool.sh','PreToolUse','Bash',{'command':'git commit -m local'})
        self.assertFalse(self.denied(p),p.stdout+p.stderr)
        self.assertEqual((self.child/'calls.log').read_text().splitlines(),[str(self.child)]*2)
        self.assertFalse((self.main/'calls.log').exists())
        self.assertNotIn('[verify-exec]',(self.main_runs/'T-local.md').read_text())

    def test_main_production_authorization_is_not_inherited(self):
        with (self.main_runs/'T-local.md').open('a') as f:f.write('- 高风险已确认 | done\n')
        p=self.hook('pre-tool.sh','PreToolUse','Edit',{'file_path':str(self.child/'application-prod.yml')})
        self.assertTrue(self.denied(p))

    def test_symlinked_runs_cannot_escape_to_main(self):
        shutil.rmtree(self.child_runs.parent)
        (self.child/'.aegis').symlink_to(self.main_runs.parent,target_is_directory=True)
        p=self.hook('post-tool.sh','PostToolUse','Read')
        self.assertNotEqual(p.returncode,0)
        self.assertEqual(self.trace(self.main_runs),[])

    def test_session_restores_assets_without_copying_main_state(self):
        (self.assets/'AEGIS.md').write_text('# Fixture worktree policy')
        shutil.copy2(SOURCE/'settings.json', self.assets/'settings.json')
        (self.assets/'rules').mkdir()
        (self.assets/'rules/INDEX.md').write_text('# Fixture rules index')
        p=self.hook('session.sh','SessionStart',extra={'source':'startup'})
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertIn('Fixture worktree policy',p.stdout)
        self.assertNotIn('总体: not_installed',p.stdout)
        self.assertEqual((self.main_runs/'.active-task').read_text().strip(),'T-local')


    def test_plain_nongit_workspace_prompt_is_not_blocked(self):
        workspace=self.base/'plain-workspace';workspace.mkdir()
        self.env['AEGIS_RUNS_DIR']=str(self.main_runs)
        p=self.hook('user-prompt.sh','UserPromptSubmit',extra={
            'cwd':str(workspace),'prompt':'downloadLogFile 你找一下,这个接口来自那些类'})
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertNotIn('cwd is not in a Git worktree',p.stderr)
        self.assertEqual(self.trace(self.main_runs),[])
        self.assertFalse((workspace/'.aegis').exists())

    def test_svn_style_workspace_read_and_dangerous_commands(self):
        workspace=self.base/'svn-workspace';workspace.mkdir();(workspace/'.svn').mkdir()
        p=self.hook('pre-tool.sh','PreToolUse','Read',{'file_path':str(workspace/'Foo.java')},extra={'cwd':str(workspace)})
        self.assertEqual(p.returncode,0,p.stderr)
        p=self.hook('pre-tool.sh','PreToolUse','Bash',{'command':'git push --force origin main'},extra={'cwd':str(workspace)})
        self.assertTrue(self.denied(p))

    def test_missing_workspace_does_not_reject_prompt_or_capture_main(self):
        p=self.hook('user-prompt.sh','UserPromptSubmit',extra={'cwd':str(self.base/'missing'),'prompt':'find interface'})
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(self.trace(self.main_runs),[])



if __name__=='__main__': unittest.main(verbosity=2)
