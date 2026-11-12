import importlib.util
import sys
import unittest
import contextlib
import io
from unittest.mock import patch
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'skills/task-completion/scripts'))
import finish_task as finish
import submit_workload as workload
import create_task as create

class CompletionDefaults(unittest.TestCase):
    def test_finish_defaults_to_authorized_eight_hours(self):
        args = finish.parse_args(['--task-no', 'T-test'])
        self.assertEqual(args.hours, '8')

    def test_worklog_defaults_and_explicit_override(self):
        args = workload.parse_args(['--task-no', 'T-test', '--description', '实际完成设计'])
        self.assertEqual(args.hours, '8')
        self.assertEqual(args.progress, '100')
        self.assertRegex(args.work_date, r'^\d{4}-\d{2}-\d{2}$')
        args = workload.parse_args(['--task-no', 'T-test', '--description', '实际完成设计', '--hours', '3', '--work-date', '2026-11-10'])
        self.assertEqual(args.hours, '3')
        self.assertEqual(args.work_date, '2026-11-10')

    def development_args(self, **changes):
        args = create.parse_args(['--task-name', '开发：主题', '--product-no', 'P', '--project-no', 'PR', '--priority', '中', '--task-type', '2', '--assignee', 'dev', '--story-num', 'S', '--pre-task', 'T', '--estimate-hours', '16', '--version-no', 'V', '--estimate-finish', '2026-12-21 23:59:59'])
        for key, value in changes.items():
            setattr(args, key, value)
        return args

    def test_development_fields_must_not_be_empty(self):
        for name in ('estimate_hours', 'version_no', 'estimate_finish', 'pre_task'):
            with self.subTest(name=name), self.assertRaises(workload.WorkloadError):
                create.build_arguments(self.development_args(**{name: ''}))

    def test_development_estimate_is_distinct_and_review_explicit(self):
        payload = create.build_arguments(self.development_args())
        self.assertEqual(payload['estimate_workload'], 16)
        self.assertEqual(payload['review_mark'], 0)
        with self.assertRaises(workload.WorkloadError):
            create.build_arguments(self.development_args(review=True))
        payload = create.build_arguments(self.development_args(review=True, reviewer='reviewer'))
        self.assertEqual(payload['review_mark'], 1)
        self.assertEqual(payload['reviewer_id'], 'reviewer')

class ScriptSequence(unittest.TestCase):
    def test_three_scripts_call_mcp_in_requested_order_without_double_hours(self):
        writes = []
        class Client:
            def __init__(self, *args, **kwargs):
                pass
            def call_tool(self, tool, arguments):
                if tool == 'get_task_info':
                    row = {'task_number': 'T-test', 'name': '架构设计测试方案', 'design_description': '测试方案设计正文', 'task_type': 106, 'product_no': 'P'}
                    if writes:
                        row['worklogs'] = [{'work_date': '2026-11-11', 'real_workload': '8'}]
                    return {'code': '200', 'data': [row]}
                writes.append((tool, arguments))
                return {'code': '200', 'message': 'success'}
        modules = (finish, workload, create)
        with contextlib.ExitStack() as stack:
            stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
            for module in modules:
                stack.enter_context(patch.object(module, 'McpClient', Client))
                stack.enter_context(patch.object(module, 'load_mcp_settings', return_value=('https://test.invalid', {})))
            self.assertEqual(finish.main(['--task-no', 'T-test', '--description', '完成设计', '--yes']), 0)
            self.assertEqual(workload.main(['--task-no', 'T-test', '--work-date', '2026-11-11', '--hours', '8', '--hours-already-recorded', '8', '--description', '完成设计', '--yes']), 0)
            self.assertEqual(create.main(['--task-name', '开发：主题', '--product-no', 'P', '--project-no', 'PR', '--priority', '中', '--task-type', '2', '--assignee', 'dev', '--story-num', 'S', '--pre-task', 'T-test', '--estimate-hours', '16', '--version-no', 'V', '--estimate-finish', '2026-12-21 23:59:59', '--yes']), 0)
        self.assertEqual([tool for tool, _ in writes], ['finish_task', 'submit_task_workload', 'create_task'])
        self.assertEqual(writes[0][1]['real_workload'], 8)
        row = writes[1][1]['workload_list'][0]
        self.assertEqual(row['real_workload'], '0')
        self.assertEqual(row['finish_percentage'], '100')
        self.assertEqual(writes[2][1]['pre_task_number'], 'T-test')

    def test_workload_delta_and_excess_validation(self):
        base = ['--task-no', 'T-test', '--description', '完成设计', '--hours', '8']
        for recorded, expected in [('0', '8'), ('3', '5'), ('8', '0')]:
            args = workload.parse_args(base + ['--hours-already-recorded', recorded])
            self.assertEqual(workload.build_arguments(args)['workload_list'][0]['real_workload'], expected)
        for recorded in ('9', 'nan', 'inf', '-1'):
            with self.subTest(recorded=recorded), self.assertRaises(workload.WorkloadError):
                workload.build_arguments(workload.parse_args(base + ['--hours-already-recorded', recorded]))

if __name__ == '__main__':
    unittest.main()
