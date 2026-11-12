"""Deterministic regression tests; no platform requests or credentials."""
import contextlib
from datetime import date, timedelta
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
TARGET = Path(os.environ.get('COMPLETION_TARGET', str(HERE / 'candidate'))).resolve()
sys.path.insert(0, str(TARGET / 'scripts'))
import finish_task as f


def row(**changes):
    return {'task_number': 'T1', 'name': '详细设计报表导出优化',
            'design_description': '报表导出优化方案', 'task_type': 103,
            'product_no': 'P1', **changes}


class Regression(unittest.TestCase):
    def test_punctuation_is_not_topic_mismatch(self):
        self.assertTrue(f.design_matches('【详细设计】报表导出优化', '## 报表导出：优化'))

    def test_hyphen_is_not_topic_mismatch(self):
        self.assertTrue(f.design_matches('详细设计-报表导出优化', '报表导出优化方案'))

    def test_empty_topic_is_not_automatically_approved(self):
        self.assertFalse(f.design_matches('详细设计', '完全无关的方案'))

    def test_short_unrelated_topic_is_rejected(self):
        self.assertFalse(f.design_matches('详细设计报表', '网关方案'))

    def test_short_matching_topic_is_allowed(self):
        self.assertTrue(f.design_matches('详细设计报表', '报表方案'))

    def test_development_word_is_preserved(self):
        self.assertFalse(f.design_matches('详细设计开发环境', '生产环境方案'))

    def test_empty_title_cannot_use_semantic_override(self):
        with self.assertRaises(f.WorkloadError):
            f.validate_ready(row(name='详细设计'), 'T1', {'topic_verified': True})

    def test_string_type_code_is_accepted(self):
        f.validate_ready(row(task_type='103'), 'T1')

    def test_conflicting_type_is_rejected(self):
        with self.assertRaises(f.WorkloadError):
            f.validate_ready(row(task_type=2, task_type_name='详细设计'), 'T1')

    def test_missing_identity_is_rejected(self):
        value = row()
        del value['task_number']
        with self.assertRaises(f.WorkloadError):
            f.validate_ready(value, 'T1')

    def test_task_selection_uses_number(self):
        self.assertEqual(f.first_task({'data': [row(task_number='T2'), row()]}, 'T1')['task_number'], 'T1')

    def test_duplicate_task_identity_is_rejected(self):
        with self.assertRaises(f.WorkloadError):
            f.first_task({'data': [row(), row()]}, 'T1')

    def test_business_error_is_not_task_data(self):
        with self.assertRaises(f.WorkloadError):
            f.first_task({'code': 500, 'data': [row()]}, 'T1')

    def args(self, *extra):
        return f.parse_args(['--task-no', 'T1', '--hours', '4', '--description', '设计完成',
                             '--work-date', date.today().isoformat(), '--yes', *extra])

    def test_nonfinite_hours_are_rejected(self):
        for value in ('NaN', 'inf', '-inf', '0', '25'):
            with self.subTest(value=value), self.assertRaises(f.WorkloadError):
                f.build_arguments(self.args('--hours=' + value), row())

    def test_mismatched_product_is_rejected(self):
        with self.assertRaises(f.WorkloadError):
            f.build_arguments(self.args('--product-no', 'OTHER'), row())

    def test_backdated_completion_is_not_misdated(self):
        args = self.args('--work-date', (date.today() - timedelta(days=1)).isoformat())
        with self.assertRaises(f.WorkloadError):
            f.build_arguments(args, row())

    def test_blank_work_description_is_rejected(self):
        with self.assertRaises(f.WorkloadError):
            f.build_arguments(self.args('--description', ' '), row())

    def test_dry_run_and_yes_are_exclusive(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            self.args('--dry-run')


class Requests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.current = row()
        self.responses = [{'code': 200, 'message': 'ok'}]
        self.calls = []
        owner = self
        class Client:
            def __init__(self, *args, **kwargs): pass
            def call_tool(self, name, args):
                owner.calls.append(name)
                if name == 'get_task_info': return {'code': 200, 'data': [owner.current]}
                response = owner.responses.pop(0)
                if isinstance(response, Exception): raise response
                return response
        self.patches = [patch.object(f, 'load_mcp_settings', return_value=('mock://devhub', {})),
                        patch.object(f, 'McpClient', Client)]
        for item in self.patches:
            item.start()
            self.addCleanup(item.stop)
        self.proof = self.root / 'verification.json'
        self.write_proof()

    def write_proof(self, **changes):
        proof = {'task_number': 'T1', 'snapshot_sha256': f.snapshot_hash(self.current),
                 'evidence': 'offline fixture: verified current task snapshot',
                 'task_state': 'in_progress', **changes}
        self.proof.write_text(json.dumps(proof))

    def run_cli(self, *extra):
        argv = ['--task-no', 'T1', '--hours', '4', '--description', '设计完成',
                '--work-date', date.today().isoformat(), '--project-dir', str(self.root),
                '--verification-file', str(self.proof), *extra]
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = f.main(argv)
        return code, json.loads(out.getvalue()) if out.getvalue() else None

    def test_success_is_submitted_once_across_invocations(self):
        self.assertEqual(self.run_cli('--yes')[0], 0)
        self.assertTrue(self.run_cli('--yes')[1]['reused'])
        self.assertEqual(self.calls.count('finish_task'), 1)

    def test_success_receipt_survives_missing_design_on_later_read(self):
        self.run_cli('--yes')
        self.current['design_description'] = ''
        self.write_proof()
        self.assertTrue(self.run_cli('--yes')[1]['reused'])
        self.assertEqual(self.calls.count('finish_task'), 1)

    def test_inspect_allows_unmatched_or_missing_design(self):
        self.current['design_description'] = ''
        self.write_proof()
        code, out = self.run_cli('--inspect')
        self.assertEqual(code, 0)
        self.assertEqual(out['snapshot_sha256'], f.snapshot_hash(self.current))
        self.assertFalse((self.root / '.aegis').exists())
        self.assertNotIn('finish_task', self.calls)

    def test_inspect_does_not_require_work_fields(self):
        with contextlib.redirect_stdout(io.StringIO()):
            code = f.main(['--task-no', 'T1', '--project-dir', str(self.root), '--inspect'])
        self.assertEqual(code, 0)
        self.assertNotIn('finish_task', self.calls)

    def test_completed_recovery_rejects_in_progress_proof(self):
        self.responses = [f.WorkloadError(f.EXIT_MCP, 'timeout')]
        self.run_cli('--yes')
        _, pending = self.run_cli('--yes')
        self.write_proof(previous_outcome='completed', attempt_sha256=pending['attempt_sha256'])
        self.assertEqual(self.run_cli('--yes', '--resolve-receipt', 'completed')[0], f.EXIT_USAGE)

    def test_dry_run_never_writes(self):
        self.assertEqual(self.run_cli('--dry-run')[0], 0)
        self.assertFalse((self.root / '.aegis').exists())
        self.assertNotIn('finish_task', self.calls)

    def test_timeout_blocks_automatic_resubmission(self):
        self.responses = [f.WorkloadError(f.EXIT_MCP, 'timeout')]
        self.assertEqual(self.run_cli('--yes')[0], f.EXIT_MCP)
        self.assertEqual(self.run_cli('--yes')[0], f.EXIT_REJECTED)
        self.assertEqual(self.calls.count('finish_task'), 1)

    def test_internal_error_is_unknown_not_safe_to_retry(self):
        self.responses = [{'code': 500, 'message': 'internal error'}]
        self.assertEqual(self.run_cli('--yes')[1]['state'], 'pending')
        self.run_cli('--yes')
        self.assertEqual(self.calls.count('finish_task'), 1)

    def test_strict_match_failure_preserves_platform_response(self):
        self.responses = [{'code': -1, 'message': '当前开启设计-开发严格匹配，不能完成'}]
        code, result = self.run_cli('--yes')
        self.assertEqual(code, f.EXIT_REJECTED)
        self.assertEqual(result['reason'], 'strict_match')
        self.assertEqual(result['platform'], {'code': -1, 'message': '当前开启设计-开发严格匹配，不能完成'})
        self.run_cli('--yes')
        self.assertEqual(self.calls.count('finish_task'), 1)

    def test_completed_task_without_receipt_is_not_resubmitted(self):
        self.write_proof(task_state='completed')
        self.assertTrue(self.run_cli('--yes')[1]['reused'])
        self.assertNotIn('finish_task', self.calls)

    def test_stale_snapshot_evidence_is_rejected(self):
        self.current['design_description'] += '已更新'
        self.assertEqual(self.run_cli('--yes')[0], f.EXIT_USAGE)
        self.assertNotIn('finish_task', self.calls)

    def test_semantic_match_can_use_bound_evidence(self):
        self.current['design_description'] = '报表导出的优化方案'
        self.write_proof(topic_verified=True)
        self.assertEqual(self.run_cli('--yes')[0], 0)

    def test_unknown_state_is_not_submitted(self):
        self.write_proof(task_state='unknown')
        self.assertEqual(self.run_cli('--yes')[0], f.EXIT_USAGE)
        self.assertNotIn('finish_task', self.calls)

    def test_pending_can_be_resolved_without_platform_write(self):
        self.responses = [f.WorkloadError(f.EXIT_MCP, 'timeout')]
        self.run_cli('--yes')
        _, pending = self.run_cli('--yes')
        self.write_proof(task_state='completed', previous_outcome='completed', attempt_sha256=pending['attempt_sha256'])
        self.assertTrue(self.run_cli('--yes', '--resolve-receipt', 'completed')[1]['local_only'])
        self.assertTrue(self.run_cli('--yes')[1]['reused'])
        self.assertEqual(self.calls.count('finish_task'), 1)

    def test_confirmed_not_applied_can_be_retried(self):
        self.responses = [f.WorkloadError(f.EXIT_MCP, 'timeout')]
        self.run_cli('--yes')
        _, pending = self.run_cli('--yes')
        self.write_proof(previous_outcome='not_applied', attempt_sha256=pending['attempt_sha256'])
        self.assertEqual(self.run_cli('--yes', '--resolve-receipt', 'not_applied')[0], 0)
        self.responses = [{'code': 200}]
        self.assertEqual(self.run_cli('--yes')[0], 0)
        self.assertEqual(self.calls.count('finish_task'), 2)

    def test_recovery_without_bound_attempt_is_rejected(self):
        self.responses = [f.WorkloadError(f.EXIT_MCP, 'timeout')]
        self.run_cli('--yes')
        self.write_proof(previous_outcome='not_applied', attempt_sha256='wrong')
        self.assertEqual(self.run_cli('--yes', '--resolve-receipt', 'not_applied')[0], f.EXIT_USAGE)
        self.assertEqual(self.calls.count('finish_task'), 1)


if __name__ == '__main__':
    unittest.main(verbosity=2)
