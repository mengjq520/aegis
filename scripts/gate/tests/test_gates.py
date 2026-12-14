import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

GATE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GATE))
import check_evidence  # noqa: E402
import check_fields  # noqa: E402
import check_manifest  # noqa: E402

CFG = json.loads((GATE / 'gate_config.json').read_text(encoding='utf-8'))


def sha(b):
    return hashlib.sha256(b).hexdigest()


class ManifestTests(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.req = self.d / 'requirements.md'
        self.des = self.d / 'technical-design.md'
        self.req.write_bytes(b'req body')
        self.des.write_bytes(b'design body')

    def manifest(self, **over):
        m = {'run': 'R1', 'task': {'number': 'T1', 'type': 103},
             'requirement': {'story_number': 'S1', 'target_version': 'v1'},
             'adopted': {'requirements': {'path': str(self.req), 'sha256': sha(b'req body'), 'source': 'T0'},
                         'design': {'path': str(self.des), 'sha256': sha(b'design body'), 'source': 'R1'}},
             'excluded': [], 'validity_basis': '编号与验收条件一致'}
        m.update(over)
        return m

    def test_ready(self):
        self.assertEqual(check_manifest.check(self.manifest(), True), [])

    def test_hash_mismatch_blocks(self):
        self.req.write_bytes(b'changed')
        self.assertIn('ADOPTED_REQUIREMENTS_INVALID', check_manifest.check(self.manifest()))

    def test_wrong_filename_blocks(self):
        wrong = self.d / 'notes.md'
        wrong.write_bytes(b'x')
        m = self.manifest()
        m['adopted']['requirements'] = {'path': str(wrong), 'sha256': sha(b'x'), 'source': 'T0'}
        self.assertIn('ADOPTED_REQUIREMENTS_INVALID', check_manifest.check(m))

    def test_design_required_for_writeback(self):
        m = self.manifest()
        del m['adopted']['design']
        self.assertEqual(check_manifest.check(m), [])
        self.assertIn('ADOPTED_DESIGN_MISSING', check_manifest.check(m, True))

    def test_adopted_and_excluded_conflict(self):
        m = self.manifest(excluded=[{'path': str(self.req), 'status': 'INVALID', 'reason': 'x'}])
        self.assertIn('ADOPTED_ARTIFACT_ALSO_EXCLUDED', check_manifest.check(m))

    def test_adopted_and_excluded_alias(self):
        alias = str(self.req.parent / '..' / self.req.parent.name / self.req.name)
        m = self.manifest(excluded=[{'path': alias, 'status': 'INVALID', 'reason': 'x'}])
        self.assertIn('ADOPTED_ARTIFACT_ALSO_EXCLUDED', check_manifest.check(m))

    def test_invalid_source_type(self):
        m = self.manifest()
        m['adopted']['requirements']['source'] = None
        self.assertIn('ADOPTED_REQUIREMENTS_INVALID', check_manifest.check(m))

    def test_excluded_needs_reason(self):
        m = self.manifest(excluded=[{'path': '/a/b.md', 'status': 'INVALID', 'reason': ''}])
        self.assertIn('EXCLUDED_ENTRY_INVALID', check_manifest.check(m))

    def test_bad_task_type(self):
        m = self.manifest(task={'number': 'T1', 'type': 104})
        self.assertIn('TASK_IDENTITY_INVALID', check_manifest.check(m))

    def test_cli_exit_codes(self):
        good = self.d / 'm.json'
        good.write_text(json.dumps(self.manifest()), encoding='utf-8')
        run = lambda p: subprocess.run([sys.executable, str(GATE / 'check_manifest.py'), str(p)], capture_output=True)
        self.assertEqual(run(good).returncode, 0)
        self.assertEqual(run(self.d / 'missing.json').returncode, 2)


class FieldTests(unittest.TestCase):
    def rec(self, **over):
        r = {'task_type': 2, 'efficiency_method': CFG['dev_task']['efficiency_method'],
             'flow': {'name': CFG['dev_task']['execution_template'], 'flowCode': 'F1', 'supported_task_types': [2]},
             'binding_readback': 'receipts/bind.json'}
        r.update(over)
        return r

    def test_ready(self):
        self.assertEqual(check_fields.check(self.rec(), CFG), [])

    def test_wrong_efficiency_method(self):
        self.assertIn('EFFICIENCY_METHOD_MISMATCH', check_fields.check(self.rec(efficiency_method='无'), CFG))

    def test_template_must_support_type(self):
        r = self.rec()
        r['flow']['supported_task_types'] = [1]
        self.assertIn('FLOW_TASK_TYPE_UNSUPPORTED', check_fields.check(r, CFG))

    def test_unreadable_binding_must_be_explained(self):
        r = self.rec()
        del r['binding_readback']
        self.assertIn('BINDING_READBACK_MISSING', check_fields.check(r, CFG))
        r['binding_readback_unavailable'] = '执行列表 API 不可用'
        self.assertEqual(check_fields.check(r, CFG), [])


class EvidenceTests(unittest.TestCase):
    def test_write_rejects_inference(self):
        errs = check_evidence.check('- [推断] 可能是旧口径，依据命名相似', for_write=True)
        self.assertTrue(errs[0].startswith('UNVERIFIED_IN_WRITE'))

    def test_write_needs_locator(self):
        self.assertTrue(check_evidence.check('- [已核实] 任务已关闭', True)[0].startswith('NO_EVIDENCE_LOCATOR'))
        self.assertEqual(check_evidence.check('- [已核实] 任务已关闭，见工时回读 receipts/w.json', True), [])

    def test_label_without_basis(self):
        self.assertTrue(check_evidence.check('[未知]')[0].startswith('LABEL_WITHOUT_BASIS'))

    def test_code_fence_ignored(self):
        self.assertEqual(check_evidence.check('```\n[推断]\n```', False), [])
        self.assertIn('VERIFIED_EVIDENCE_MISSING', check_evidence.check('```\n[推断]\n```', True))

    def test_empty_and_unlabelled_write_rejected(self):
        for value in ('', '所有测试通过', '~~~\n[已核实] 已测试 test.log\n~~~'):
            self.assertIn('VERIFIED_EVIDENCE_MISSING', check_evidence.check(value, True))

    def test_unclosed_fence_rejected(self):
        self.assertIn('UNCLOSED_CODE_FENCE', check_evidence.check('[已核实] 已回读 task.json\n```\n[未知] 未知内容', True))

    def test_separate_evidence_cli(self):
        with tempfile.TemporaryDirectory() as d:
            body, ev = Path(d) / 'body.md', Path(d) / 'evidence.md'
            body.write_text('设计正文', encoding='utf-8')
            ev.write_text('[已核实] 已回读 task.json', encoding='utf-8')
            run = lambda evidence: subprocess.run([sys.executable, str(GATE / 'check_evidence.py'), str(body), '--for-write', '--evidence', str(evidence)], capture_output=True).returncode
            self.assertEqual(run(ev), 0)
            self.assertEqual(run(body), 2)
            ev.write_text('没有证据标签', encoding='utf-8')
            self.assertEqual(run(ev), 2)


if __name__ == '__main__':
    unittest.main()
