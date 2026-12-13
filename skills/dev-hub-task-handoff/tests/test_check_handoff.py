import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import check_handoff as gate
from test_gate import Receipts


class HandoffTests(Receipts, unittest.TestCase):
    def batch(self, kind=104, error=None, pending=False):
        source = dict(number='T1', story_number='S1', type=kind, product_no='P', version='v1',
                      status=1 if error else 2)
        close = self.make('close', kind)
        self.hours(close)
        close['readback'].update(status=source['status'], product_no='P', error=error)
        actions = dict(close=self.seal(close))
        if error:
            work = self.make('workload', kind)
            self.hours(work)
            actions['workload'] = self.seal(work)
        drafts = [dict(change=x, name=x, description='scope', acceptance='verify') for x in ('A', 'B')]
        if kind == 104:
            actions['requirement'] = self.seal(self.make('requirement', kind))
            key, dest = 'requirements.md', 103
            drafts = drafts[:1]
        else:
            for name in ('design', 'writeback', 'upload', 'dev-task'):
                op = self.make(name)
                if name == 'dev-task':
                    op['drafts'] = drafts
                actions[name] = self.seal(op)
            key, dest = 'technical-design.md', 2
        doc = close['recovery_manifest'][key]
        targets = []
        for draft in drafts:
            number = 'T' + draft['change']
            create = self.make('create', kind)
            config = gate.fields.defaults(dest)
            template = config.pop('template')
            create['fields'] = dict(config, task_type=dest, task_name=draft['name'], task_description='scope',
                                    product_no='P', story_num='S1', pre_task_number='T1', task_source='需求',
                                    assignee_id='A', priority_name='高')
            create['readback'].update(number=number, fields=create['fields'].copy())
            if dest == 2:
                create['readback']['fields']['efficiency_type_name'] = 'aigcAssistOtherTools'
            bind, start = self.make('bind', dest), self.make('start', dest)
            for op in (bind, start):
                op['task'] = op['readback']['task'] = number
            bind['template'] = dict(name=template, taskTypes=[dest], flowCode='F', matches=1)
            bind['readback'].update(flowCode='F', product_no='P')
            rejection = 'PREDECESSOR_NOT_COMPLETED' if pending else None
            status = 0 if pending else 1
            start['readback'].update(status=status, error=rejection)
            context = dict(task=number, version='v1', story='S1', sha256=doc['sha256'], status=status)
            targets.append(dict(draft, type=dest, number=number, status=status, start_error=rejection,
                                context_handoff=self.archive(context),
                                actions=dict(create=self.seal(create), bind=self.seal(bind), start=self.seal(start))))
        return dict(source=source, document=doc, actions=actions, completion_error=error,
                    design_reason='method detail', targets=targets)

    def test_ready_before_create_and_release(self):
        for kind in (104, 103):
            record = self.batch(kind)
            for release in (False, True):
                result = gate.check(record, release)
                self.assertEqual(result['outcome'], 'READY', result)

    def test_rejection_is_only_a_warning_with_corresponding_readbacks(self):
        for kind, error in ((104, 'STRICT_MATCH_UNSUPPORTED'), (103, 'PREDECESSOR_NOT_COMPLETED')):
            record = self.batch(kind, error, True)
            result = gate.check(record, True)
            self.assertEqual(result['outcome'], 'CONTINUE_WITH_WARNINGS', result)
            self.assertIn('TARGET_PENDING_PREDECESSOR', result['warnings'])
            del record['actions']['workload']
            self.assertEqual(gate.check(record, True)['outcome'], 'BLOCKED')

    def test_source_evidence_is_required(self):
        for name in ('close', 'design', 'dev-task', 'writeback', 'upload'):
            record = self.batch(103)
            record['actions'][name] = 'READY'
            self.assertEqual(gate.check(record)['outcome'], 'BLOCKED')
        record = self.batch()
        record['source']['status'] = 1
        self.assertIn('SOURCE_NOT_CLOSED', gate.check(record)['errors'])
        record = self.batch()
        Path(record['document']['path']).write_text('changed')
        self.assertEqual(gate.check(record)['outcome'], 'BLOCKED')

    def test_partial_duplicate_or_mismatched_batch(self):
        for key in ('create', 'bind', 'start'):
            record = self.batch(103)
            a, b = record['targets']
            b['actions'][key] = a['actions'][key]
            self.assertEqual(gate.check(record, True)['outcome'], 'BLOCKED')
        for key in ('number', 'change', 'context_handoff'):
            record = self.batch(103)
            a, b = record['targets']
            b[key] = a[key]
            self.assertEqual(gate.check(record, True)['outcome'], 'BLOCKED')
        record = self.batch(103)
        record['targets'].pop()
        self.assertEqual(gate.check(record, True)['outcome'], 'BLOCKED')
