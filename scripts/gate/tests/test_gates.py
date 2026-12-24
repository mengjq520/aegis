import hashlib
import json
import os
import shutil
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

    def test_blocking_question_in_adopted_artifacts_blocks(self):
        blocked_des = '| Q001 | 目标分支未建立 | 模块1 | 架构组 | 待确认（阻塞） |\n'.encode('utf-8')
        self.des.write_bytes(blocked_des)
        m = self.manifest()
        m['adopted']['design']['sha256'] = sha(blocked_des)
        self.assertIn('ADOPTED_DESIGN_BLOCKED', check_manifest.check(m, require_design=True))

        blocked_req = '| Q-1 | 规则未决 | 范围 | 待确认（阻塞） | 待原件 |\n'.encode('utf-8')
        self.req.write_bytes(blocked_req)
        m2 = self.manifest()
        m2['adopted']['requirements']['sha256'] = sha(blocked_req)
        m2['adopted']['design']['sha256'] = sha(blocked_des)
        self.assertIn('ADOPTED_REQUIREMENTS_BLOCKED', check_manifest.check(m2, require_design=False))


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
        self.assertTrue(check_evidence.check('- [已核实] 已回读完成', True)[0].startswith('NO_EVIDENCE_LOCATOR'))
        with tempfile.TemporaryDirectory() as d:
            receipt = Path(d) / 'receipts' / 'w.json'
            receipt.parent.mkdir(parents=True)
            receipt.write_text('{"ok": true}\n', encoding='utf-8')
            self.assertEqual(check_evidence.check('- [已核实] 任务已关闭，见 receipts/w.json:1', True, roots=[d]), [])
            self.assertTrue(any(e.startswith('EVIDENCE_LINE_OUT_OF_RANGE')
                                for e in check_evidence.check('- [已核实] 任务已关闭，见 receipts/w.json:99', True, roots=[d])))
            self.assertTrue(any(e.startswith('EVIDENCE_FILE_NOT_FOUND')
                                for e in check_evidence.check('- [已核实] 见 foo.md', True, roots=[d])))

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
            body, ev, task_json = Path(d) / 'body.md', Path(d) / 'evidence.md', Path(d) / 'task.json'
            body.write_text('设计正文', encoding='utf-8')
            task_json.write_text('{"status": 2}\n', encoding='utf-8')
            ev.write_text('[已核实] 已回读 task.json:1', encoding='utf-8')
            run = lambda evidence: subprocess.run([sys.executable, str(GATE / 'check_evidence.py'), str(body), '--for-write', '--evidence', str(evidence)], capture_output=True).returncode
            self.assertEqual(run(ev), 0)
            self.assertEqual(run(body), 2)
            ev.write_text('[已核实] 见 foo.md', encoding='utf-8')
            self.assertEqual(run(ev), 2)
            ev.write_text('没有证据标签', encoding='utf-8')
            self.assertEqual(run(ev), 2)


@unittest.skipUnless(shutil.which('git') and shutil.which('sh'), 'Git and sh required')
class CommitTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name)
        self.env = dict(os.environ, GIT_CONFIG_NOSYSTEM='1',
                        GIT_CONFIG_GLOBAL=str(self.repo / 'empty-config'))
        (self.repo / 'empty-config').touch()
        (self.repo / 'no-hooks').mkdir()
        self.script = GATE.parents[1] / 'skills/git-commit/script/git-commit.sh'
        self.record_script = GATE.parents[1] / 'skills/git-commit/script/record-verification.sh'
        self.git('init', '-q')
        self.git('config', 'user.name', 'Test')
        self.git('config', 'user.email', 'test@example.invalid')
        self.git('config', 'commit.gpgsign', 'false')
        self.git('config', 'core.hooksPath', str(self.repo / 'no-hooks'))
        self.file = self.repo / 'work.txt'
        self.file.write_text('before', encoding='utf-8')
        self.git('add', 'work.txt')
        self.git('commit', '-qm', 'initial')
        self.head = self.git('rev-parse', 'HEAD')
        self.file.write_text('after', encoding='utf-8')
        self.git('add', 'work.txt')
        self.tree = self.git('write-tree')
        self.msg = self.repo / 'message.txt'
        self.good_message = '[修改单编号]:T1\n[缺陷编号]:\n[任务编号]:T1\n[需求编号]:S1\n[修改补充说明]:验证修复\n'
        self.msg.write_text(self.good_message, encoding='utf-8')

    def git(self, *args):
        return subprocess.check_output(['git', *args], cwd=self.repo,
                                       env=self.env, text=True).strip()

    def record(self, *cmd, receipt=None):
        args = ['sh', str(self.record_script)]
        if receipt is not None:
            args.extend(['--receipt', str(receipt)])
        args.append('--')
        args.extend(cmd)
        return subprocess.run(args, cwd=self.repo, env=self.env, capture_output=True, text=True)

    def commit(self, extra_args=(), **over):
        env = dict(self.env)
        env.update(over)
        return subprocess.run(['sh', str(self.script), '-f', str(self.msg), *extra_args],
                              cwd=self.repo, env=env, capture_output=True, text=True)

    def test_valid_commit_with_verification_receipt_succeeds(self):
        rec = self.record('python3', '-c', 'print("tests ok")')
        self.assertEqual(rec.returncode, 0, rec.stderr)
        result = self.commit()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.git('rev-parse', 'HEAD^{tree}'), self.tree)
        self.assertEqual(self.git('rev-parse', 'HEAD^'), self.head)

    def test_env_vars_alone_without_receipt_rejected(self):
        result = self.commit(AEGIS_EXPECTED_HEAD=self.head, AEGIS_EXPECTED_TREE=self.tree)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('缺少验证回执', result.stderr)
        self.assertEqual(self.git('rev-parse', 'HEAD'), self.head)

    def test_failed_verification_receipt_rejected(self):
        rec = self.record('python3', '-c', 'import sys; sys.exit(1)')
        self.assertEqual(rec.returncode, 1)
        result = self.commit()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('退出码非 0', result.stderr)
        self.assertEqual(self.git('rev-parse', 'HEAD'), self.head)

    def test_changed_index_after_receipt_rejected(self):
        self.assertEqual(self.record('python3', '-c', 'print("ok")').returncode, 0)
        self.file.write_text('different', encoding='utf-8')
        self.git('add', 'work.txt')
        self.assertNotEqual(self.commit().returncode, 0)
        self.assertEqual(self.git('rev-parse', 'HEAD'), self.head)

    def test_invalid_staged_controlled_doc_rejected_at_commit_boundary(self):
        bad_doc = self.repo / '.aegis' / 'dev-hub-evidence' / 'S1' / 'requirements.md'
        bad_doc.parent.mkdir(parents=True, exist_ok=True)
        bad_doc.write_text('# 需求澄清：未校验文档\n- 需求编号：S1\n', encoding='utf-8')
        self.git('add', str(bad_doc))
        self.assertEqual(self.record('python3', '-c', 'print("ok")').returncode, 0)
        result = self.commit()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('未通过门禁校验的受控文档', result.stderr)
        self.assertEqual(self.git('rev-parse', 'HEAD'), self.head)

    def test_invalid_template_rejected(self):
        self.assertEqual(self.record('python3', '-c', 'print("ok")').returncode, 0)
        for message in (self.good_message.replace('[任务编号]:T1', '[任务编号]:'),
                        self.good_message + '[任务编号]:T2\n',
                        self.good_message.replace('[修改单编号]:T1\n', '')):
            self.msg.write_text(message, encoding='utf-8')
            self.assertNotEqual(self.commit().returncode, 0)
            self.assertEqual(self.git('rev-parse', 'HEAD'), self.head)


class RequirementConsistencyTests(unittest.TestCase):
    # Synthetic document conforming to the current three-column AC template.
    def sample(self):
        return """# 需求澄清：保证金规则
- 需求编号：S1
- 需求分析任务：T1
- 目标版本：V1
- 客户：通用
- 更新时间：2026-12-14

## 1. 背景与目标
核验保证金规则。
## 2. 需求来源与附件核验
原始需求与确认记录。
## 3. 范围与非目标
仅保证金。
## 4. 业务需求
| 规则编号 | 业务规则描述 | 处理方式 |
|---|---|---|
| BR-001 | 保证金 | 按比例计算 |
## 5. 功能需求
| 功能编号 | 功能名称 | 功能描述 | 优先级 |
|---|---|---|---|
| FR-001 | 计算 | 保证金计算 | 高 |
## 6. 数据需求
不涉及：无新增数据契约。
## 7. 接口需求
不涉及：无新增接口。
## 8. 非功能需求
不涉及：无新增非功能要求。
## 9. 异常及边界场景
| 编号 | 异常场景 | 预期处理方式 |
|---|---|---|
| EX-001 | 无持仓 | 不计算 |
## 10. 现状与证据
代码快照基线：不涉及：仅业务分析
| 结论 | 证据 |
|---|---|
| 目标口径 | 原始需求 |
## 11. 验收标准
| AC | 验收条件（可观测） | 对应 |
|---|---|---|
| AC-1 | 保证金100乘50%为50 | BR-001 / FR-001 |
## 12. 待确认问题与默认采用
| 编号 | 问题 | 影响 | 状态 | 默认采用值及依据 |
|---|---|---|---|---|
| Q-1 | 文案 | 不影响计算 | 已确认 | 原始需求 |
## 13. 设计类型建议
不涉及：仅需求分析节点
"""

    def run_requirement_checker(self, doc):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'requirements.md'
            path.write_text(doc, encoding='utf-8')
            script = GATE.parents[1] / 'skills/requirements-spec/scripts/check_requirements.py'
            return subprocess.run([sys.executable, str(script), str(path)],
                                  capture_output=True, text=True, encoding='utf-8')

    def test_valid_requirement(self):
        r = self.run_requirement_checker(self.sample())
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_duplicate_sections_and_rule_ids(self):
        for doc in (self.sample().replace('## 4. 业务需求', '## 4. 业务需求\n## 4. 业务需求'),
                    self.sample().replace('| BR-001 | 保证金 | 按比例计算 |',
                                          '| BR-001 | 保证金 | 按比例计算 |\n| BR-001 | 保证金 | 按比例计算 |')):
            r = self.run_requirement_checker(doc)
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertIn('重复', r.stdout)

    def test_confirmed_or_assumed_questions_need_basis(self):
        for state in ('已确认', '默认采用'):
            r = self.run_requirement_checker(self.sample().replace('| 已确认 | 原始需求 |', f'| {state} | — |'))
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertIn('裁决依据', r.stdout)

    def test_empty_acceptance_rejected(self):
        r = self.run_requirement_checker(self.sample().replace('保证金100乘50%为50', ''))
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn('缺少验收条件', r.stdout)

    def test_valid_blocked_document_preserves_exit_three(self):
        r = self.run_requirement_checker(self.sample().replace('| 已确认 | 原始需求 |', '| 待确认（阻塞） | — |'))
        self.assertEqual(r.returncode, 3, r.stdout + r.stderr)


if __name__ == '__main__':
    unittest.main()
