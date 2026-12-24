import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('gate', Path(__file__).parents[1] / 'scripts/check_handoff.py')
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


class HandoffTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        path = Path(self.temp.name) / 'requirements.md'
        path.write_text('Final requirements')
        self.record = {
            'source': {'type': 104, 'number': 'R1', 'status': 2, 'story_number': 'S1', 'product_no': 'P1'},
            'target': {'type': 103, 'name': 'Design', 'description': 'Scope', 'number': 'D1',
                       'status': 1, 'pre_task_number': 'R1', 'story_number': 'S1', 'product_no': 'P1'},
            'document': {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()},
            'workload': {'activities': [{'description': 'Analysis', 'hours': 1.5}],
                         'basis': 'activity_estimate', 'registered_hours': 1.5},
            'evidence': {'source_readback': 'task-info', 'workload_readback': 'workload-list',
                         'target_readback': 'task-info', 'context_handoff': 'node-input'}}

    def test_ready_before_create_and_release(self):
        self.assertEqual(gate.check(self.record)['outcome'], 'READY')
        self.assertEqual(gate.check(self.record, True)['outcome'], 'READY')

    def test_strict_match_continues_with_warning(self):
        self.record['evidence']['completion_error'] = 'STRICT_MATCH_UNSUPPORTED'
        self.record['source']['status'] = 1
        result = gate.check(self.record, True)
        self.assertEqual(result['outcome'], 'CONTINUE_WITH_WARNINGS')
        self.assertIn('STRICT_MATCH_UNSUPPORTED', result['warnings'])

    def test_predecessor_rejection_keeps_created_task_and_continues(self):
        self.record['source']['status'] = 1
        self.record['evidence']['completion_error'] = 'STRICT_MATCH_UNSUPPORTED'
        self.record['target']['status'] = 0
        self.record['evidence']['start_error'] = 'PREDECESSOR_NOT_COMPLETED'
        result = gate.check(self.record, True)
        self.assertEqual(result['outcome'], 'CONTINUE_WITH_WARNINGS')
        self.assertIn('TARGET_PENDING_PREDECESSOR', result['warnings'])

    def test_active_source_blocks(self):
        self.record['source']['status'] = 1
        self.assertIn('SOURCE_NOT_CLOSED', gate.check(self.record)['errors'])

    def test_estimate_alone_is_not_workload(self):
        self.record['workload'] = {'estimate_workload': 8}
        self.assertIn('WORKLOAD_INPUT_INVALID', gate.check(self.record)['errors'])

    def test_missing_or_duplicate_workload_blocks(self):
        for value in (0, 3):
            self.record['workload']['registered_hours'] = value
            self.assertIn('WORKLOAD_NOT_RECONCILED', gate.check(self.record)['errors'])

    def test_changed_document_blocks(self):
        Path(self.record['document']['path']).write_text('Changed')
        self.assertIn('SOURCE_DOCUMENT_MISMATCH', gate.check(self.record)['errors'])

    def test_wrong_downstream_context_blocks(self):
        self.record['target']['pre_task_number'] = 'OTHER'
        del self.record['evidence']['context_handoff']
        errors = gate.check(self.record, True)['errors']
        self.assertIn('PREDECESSOR_MISMATCH', errors)
        self.assertIn('TARGET_HANDOFF_UNCONFIRMED', errors)

    def test_canceled_target_cannot_release(self):
        self.record['target']['status'] = 3
        self.assertIn('TARGET_NOT_ACTIVE', gate.check(self.record, True)['errors'])

    def test_design_requires_writeback(self):
        self.record['source']['type'] = 103
        self.record['target']['type'] = 2
        self.assertIn('DESIGN_WRITEBACK_NOT_READY', gate.check(self.record)['errors'])

    def test_blocked_source_document_cannot_handoff(self):
        des = Path(self.temp.name) / 'technical-design.md'
        body = '# 详细设计说明书\n\n| Q001 | 目标分支未建立 | 模块1 | 架构组 | 待确认（阻塞） |\n'
        des.write_text(body, encoding='utf-8')
        self.record['source']['type'] = 103
        self.record['target']['type'] = 2
        self.record['evidence']['design_writeback'] = 'READY'
        self.record['document'] = {'path': str(des), 'sha256': hashlib.sha256(des.read_bytes()).hexdigest()}
        self.assertIn('SOURCE_DOCUMENT_BLOCKED', gate.check(self.record)['errors'])


if __name__ == '__main__':
    unittest.main()
