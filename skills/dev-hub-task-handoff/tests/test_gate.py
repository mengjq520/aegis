import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

GATE = Path(__file__).resolve().parents[1] / 'scripts/check_gate.py'
ROOT = GATE.parents[3]


class Receipts:
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.path = self.home / 'operation.json'
        self.doc = self.home / 'technical-design.md'
        self.design = self.doc_digest('technical-design.md')
        self.doc_digest('requirements.md')

    def doc_digest(self, name):
        path = self.home / name
        body = '# ' + name + '\n示例定稿'
        if name == 'technical-design.md':
            body = '# 详细设计说明书\n- 设计类型：103 详细设计\n- 设计任务：T1\n- 需求编号：S1\n- 目标版本：v1\n'
        path.write_text(body, encoding='utf-8')
        return hashlib.sha256(path.read_bytes()).hexdigest()

    def make(self, action, kind=103):
        identity = dict(task='T1', story='S1', version='v1')
        manifest = dict(identity, run='r1', excluded=[])
        for name in ('requirements.md', 'technical-design.md'):
            path = self.home / name
            manifest[name] = dict(path=str(path), story='S1', version='v1', source_task='T1',
                                  final=True, basis='review', sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        proof = {key: dict(label='[已核实]', ref=key) for key in ('identity', 'source', 'authorization', 'readback')}
        return dict(identity, action=action, type=kind, evidence=proof, recovery_manifest=manifest,
                    sha256=self.design, field_sha256=self.design, attachment_sha256=self.design,
                    current_sha256='', status=0, readback=dict(task='T1', status=1, sha256=self.design,
                    name=self.doc.name, file_id='01'))

    def hours(self, op):
        op['workload'] = dict(date='2026-01-01', activities=[dict(hours=1.5, description='review')],
                              basis='activity_estimate', ledger_ref='log', registered_hours=1, real_workload=.5)
        op['readback'].update(registered_hours=1.5, date='2026-01-01', status=2)

    def archive(self, data):
        raw = json.dumps(data).encode()
        digest = hashlib.sha256(raw).hexdigest()
        path = self.home / (digest + '.json')
        path.write_bytes(raw)
        return dict(ref=str(path), sha256=digest)

    def seal(self, op):
        return self.archive(op)


class Gates(Receipts, unittest.TestCase):
    def run_gate(self, op, phase='before', code=0):
        self.path.write_text(json.dumps(op), encoding='utf-8')
        result = subprocess.run([sys.executable, str(GATE), phase, op['action'], str(self.path)], capture_output=True)
        self.assertEqual(result.returncode, code, (result.stdout, result.stderr))
        self.assertEqual(json.loads(result.stdout)['outcome'], 'READY' if not code else 'BLOCKED')

    def both(self, op):
        self.run_gate(op)
        self.run_gate(op, 'after')

    def test_business_block_precedes_close(self):
        op = self.make('requirement', 104)
        self.run_gate(op)
        doc = op['recovery_manifest']['requirements.md']
        path = Path(doc['path'])
        path.write_text('| Q-1 | 待确认（阻塞） |', encoding='utf-8')
        doc['sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
        self.run_gate(op, code=2)

    def test_status_options_in_template_header_do_not_block(self):
        self.doc.write_text(self.doc.read_text(encoding='utf-8') + '| 当前状态（已确认/默认采用/待确认（阻塞）） | 影响 |', encoding='utf-8')
        self.both(self.make('design'))

    def test_intake(self):
        op = self.make('intake', 104)
        op['task'] = op['readback']['task'] = op['story']
        op['fields'] = dict(story_num='S1', task_type=104, task_source='需求', product_no='P',
                            task_name='分析', task_description='scope', assignee_id='A', priority_name='高')
        op['readback'].update(number='T1', fields=op['fields'].copy())
        self.both(op)
        op['fields']['story_num'] = 'other'
        self.run_gate(op, code=2)

    def test_invalid_source_and_stale_upload(self):
        op = self.make('upload')
        op['recovery_manifest']['excluded'] = [dict(path=str(self.doc), reason='invalid')]
        self.run_gate(op, code=2)
        op['recovery_manifest']['excluded'] = []
        self.doc.write_text('changed')
        self.run_gate(op, code=2)
        self.path.write_text(json.dumps(op))
        result = subprocess.run([sys.executable, str(ROOT / 'skills/design-plan-writeback/scripts/upload_markdown_attachment.py'),
                                 '--file', str(self.doc), '--receipt', str(self.path), '--task-number', 'T1'],
                                capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn('门禁', json.loads(result.stdout)['message'])

    def test_unverified_write_or_wrong_readback(self):
        op = self.make('writeback')
        op['current_sha256'] = 'different'
        self.run_gate(op, code=2)
        op['current_sha256'] = ''
        for label in ('[未知]', '[推断]'):
            op['evidence']['source']['label'] = label
            self.run_gate(op, code=2)
        op = self.make('upload')
        op['readback']['sha256'] = 'different'
        self.run_gate(op, 'after', 2)
        op = self.make('start')
        op['readback']['task'] = 'other'
        self.run_gate(op, 'after', 2)

    def test_evidence_needs_reference_and_rejection(self):
        op = self.make('start')
        op['evidence']['source']['ref'] = ' '
        self.run_gate(op, code=2)
        op = self.make('start')
        op['readback']['error'] = 'rejected'
        self.run_gate(op, 'after', 2)

    def test_evidence_fingerprint(self):
        op = self.make('writeback')
        proof = self.home / 'proof.json'
        proof.write_text('{}', encoding='utf-8')
        op['evidence']['source'].update(ref=str(proof), sha256=self.design)
        self.run_gate(op, code=2)
        op['evidence']['source']['sha256'] = hashlib.sha256(proof.read_bytes()).hexdigest()
        self.both(op)

    def test_workload_replay(self):
        op = self.make('workload')
        self.hours(op)
        self.both(op)
        for value in (0, -1, .25, 1.5, True, float('nan')):
            op['workload']['real_workload'] = value
            self.run_gate(op, code=2)
        self.hours(op)
        op['workload']['registered_hours'] = 1.5
        self.run_gate(op, code=2)

    def test_delivery_actions(self):
        self.both(self.make('requirement', 104))
        for source, target in [(104, 103), (103, 2)]:
            if source == 103:
                for action in ('design', 'writeback', 'upload'):
                    self.both(self.make(action))
                op = self.make('dev-task')
                op['drafts'] = [dict(change='x', name='test', description='scope', acceptance='check')]
                self.both(op)
            op = self.make('close', source)
            self.hours(op)
            self.both(op)
            op = self.make('create', source)
            config = json.loads(subprocess.check_output([sys.executable, str(GATE), 'defaults', str(target)]))
            name = config.pop('template')
            op['fields'] = dict(config, task_type=target, task_source='需求', story_num='S1', product_no='P',
                                pre_task_number='T1', task_name='test', task_description='detail',
                                assignee_id='A', priority_name='高')
            op['readback'].update(number='T2', fields=op['fields'].copy())
            if target == 2:
                op['readback']['fields']['efficiency_type_name'] = 'aigcAssistOtherTools'
            self.both(op)
            op['fields']['efficiency_type_name'] = 'wrong'
            self.run_gate(op, code=2)
            op = self.make('bind', target)
            op['template'] = dict(name=name, taskTypes=[target], flowCode='flow', matches=1)
            op['readback']['flowCode'] = 'flow'
            self.both(op)
            op['template']['taskTypes'] = []
            self.run_gate(op, code=2)
            self.both(self.make('start', target))
        for action in ('release', 'finish'):
            op = self.make(action, 2)
            op['fields'] = dict(modified_file='x', edit_description='change', suggestion='test',
                                integrate_attention='无', self_test_desc='pass')
            op['confirmed_fields'] = op['readback']['fields'] = op['fields'].copy()
            op['efficiency_type_name'] = 'verified'
            self.hours(op)
            self.both(op)
            op['readback']['fields']['modified_file'] = 'other'
            self.run_gate(op, 'after', 2)
