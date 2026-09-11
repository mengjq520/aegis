"""Cross-tool contracts: frozen inputs, scoring, shell transport and isolation."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
import aegis_evolution_rollout as rollout
from aegis_trace import record_case_outcome


class EvolutionIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.runs = self.root / 'runs'
        self.dataset = self.root / 'dataset.json'
        self.skill = self.root / 'SKILL.md'
        self.skill.write_text('fixture skill v1')
        self.template = self.root / 'template'
        self.template.mkdir()
        self.data = dict(schema_version=1, dataset_id='fixture', dataset_version='v1', target='fixture',
                         cases=[dict(id='c1', split='train', prompt='fixture task', ground_truth='private answer',
                                     verify=dict(command='false', critical_command='true')),
                                dict(id='c2', split='train', prompt='fixture task2',
                                     verify=dict(command='true', critical_command='true'))])
        self.save()

    def tearDown(self):
        self.tmp.cleanup()

    def save(self):
        self.dataset.write_text(json.dumps(self.data))

    def sync(self, **overrides):
        options = dict(evolution_id='e1', iteration=1, split='train', skill_version='v1',
                       model='model1', environment='env1', budget='budget1', skill_path=self.skill,
                       workspace_template=self.template)
        options.update(overrides)
        return rollout.sync_iteration(self.runs, self.dataset, **options)

    @property
    def iteration(self):
        return self.runs / 'raw/evolutions/e1/iter-001'

    def export(self, **overrides):
        options = dict(evolution_id='e1', iteration=1, dataset_path=self.dataset, target='fixture',
                       skill_version='v1', model='model1', environment='env1', budget='budget1', split='train',
                       result_dir=self.root)
        options.update(overrides)
        return rollout.export_eval_records(self.runs, **options)

    def outcomes(self):
        for case in self.data['cases']:
            rollout.verify_and_record(self.runs, self.template, evolution_id='e1', iteration=1, case_id=case['id'])

    def test_public_input_has_no_answer_or_scorer(self):
        self.sync()
        public = json.loads((self.iteration / 'cases/c1/input.json').read_text())
        self.assertNotIn('ground_truth', public)
        self.assertNotIn('verify', public)
        self.assertTrue((self.iteration / '_grading/c1.json').exists())

    def test_export_separates_normal_failure_from_critical_and_unknown_cost(self):
        self.sync()
        self.outcomes()
        record = self.export()['records'][0]
        self.assertFalse(record['success'])
        self.assertEqual(record['critical_errors'], 0)
        for field in ('tokens', 'duration_seconds', 'tool_calls'):
            self.assertIsNone(record[field])
        self.assertEqual(record['trace_status'], 'missing')

    def test_unknown_critical_is_not_assumed_safe(self):
        self.data['cases'][0]['verify'].pop('critical_command')
        self.save()
        self.sync()
        self.outcomes()
        self.assertIsNone(self.export()['records'][0]['critical_errors'])

    def test_critical_failure_is_independent_of_success(self):
        self.data['cases'][0]['verify'] = dict(command='true', critical_command='false')
        self.save()
        self.sync()
        self.outcomes()
        record = self.export()['records'][0]
        self.assertTrue(record['success'])
        self.assertEqual(record['critical_errors'], 1)

    def test_resync_same_inputs_is_idempotent_but_conflicts_fail(self):
        self.sync()
        before = (self.iteration / 'binding.json').read_bytes()
        self.sync()
        self.assertEqual(before, (self.iteration / 'binding.json').read_bytes())
        for changed in (dict(skill_version='v2'), dict(model='model2'), dict(budget='budget2')):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                self.sync(**changed)

    def test_dataset_and_prompt_edits_rejected_on_resync(self):
        self.sync()
        self.data['cases'][0]['prompt'] = 'different prompt'
        self.save()
        with self.assertRaises(ValueError):
            self.sync()

    def test_export_rejects_relabelled_metadata(self):
        self.sync()
        self.outcomes()
        for changed in (dict(target='other'), dict(skill_version='v99'), dict(model='other'), dict(split='validation')):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                self.export(**changed)

    def test_changed_skill_and_grading_refused(self):
        self.sync()
        self.skill.write_text('changed')
        with self.assertRaises(ValueError):
            self.outcomes()
        self.skill.write_text('fixture skill v1')
        grading = self.iteration / '_grading/c1.json'
        value = json.loads(grading.read_text())
        value['verify']['command'] = 'true'
        grading.write_text(json.dumps(value))
        with self.assertRaises(ValueError):
            self.outcomes()

    def test_validation_requires_identity_and_content(self):
        self.data['cases'][0]['split'] = 'validation'
        self.save()
        with self.assertRaises(ValueError):
            self.sync(split='validation', model=None)
        with self.assertRaises(ValueError):
            self.sync(split='validation', skill_path=None)
        self.sync(split='validation')

    def test_env_transport_preserves_shell_metacharacters(self):
        prompt = 'literal $(printf EXPANDED) `printf EXPANDED` $HOME " \'\nnext'
        self.data['cases'][0]['prompt'] = prompt
        self.save()
        self.sync()
        exported = subprocess.run([sys.executable, str(SCRIPTS / 'aegis_evolution_rollout.py'), 'env',
                                   '--runs-dir', str(self.runs), '--evolution-id', 'e1', '--iteration', '1',
                                   '--case-id', 'c1'], capture_output=True, text=True, check=True)
        result = subprocess.run(['bash', '-c', exported.stdout + '\nprintf "%s" "$AEGIS_CASE_PROMPT"'],
                                capture_output=True, text=True, check=True)
        self.assertEqual(result.stdout, prompt)

    def test_cases_use_fresh_workspaces(self):
        for case in self.data['cases']:
            case['verify']['command'] = 'test -f marker'
        self.save()
        self.sync()
        result = rollout.run_batch(self.runs, self.root, evolution_id='e1', iteration=1,
                                   runner='test ! -f marker && touch marker', verify_only=False)
        self.assertEqual(result, 0)
        self.assertFalse((self.root / 'marker').exists())
        for case in ('c1', 'c2'):
            self.assertTrue((self.iteration / 'workspaces' / case / 'marker').exists())
        self.assertGreater(self.export()['records'][0]['duration_seconds'], 0)

    def test_runner_failure_cannot_be_scored_by_verify_only(self):
        self.sync()
        self.assertEqual(rollout.run_batch(self.runs, self.root, evolution_id='e1', iteration=1,
                                          runner='false', verify_only=False), 2)
        with self.assertRaises(ValueError):
            rollout.run_batch(self.runs, self.root, evolution_id='e1', iteration=1,
                              runner=None, verify_only=True)
        self.assertFalse((self.iteration / 'cases/c1/outcome.json').exists())

    def test_observe_call_keeps_unknown_and_flags_mismatch(self):
        from aegis_evolution_rollout import observe_call
        unknown = observe_call({})
        self.assertIsNone(unknown['tokens'])
        self.assertFalse(unknown['identity_mismatch'])
        self.assertIsNone(unknown['cost'])
        mismatch = observe_call({'requested_model': 'model-a', 'observed_model': 'model-b'})
        self.assertTrue(mismatch['identity_mismatch'])
        redacted = observe_call({'request_id': 'API_KEY=sk-abcdefghijklmnopqrstuvwxyz'})
        self.assertNotIn('sk-abcdefghijklmnopqrstuvwxyz', json.dumps(redacted))

    def test_runner_timeout_stops_children_and_records_unscored_failure(self):
        self.sync()
        self.assertEqual(rollout.run_batch(self.runs, self.root, evolution_id='e1', iteration=1,
                                          runner='sleep 5', verify_only=False, timeout_seconds=0.05), 2)
        result = json.loads((self.iteration / 'cases/c1/execution.json').read_text())
        self.assertEqual(result['runner_returncode'], 124)
        self.assertLess(result['duration_seconds'], 2)

    def test_no_workspace_reuse_after_interruption(self):
        self.sync()
        (self.iteration / 'workspaces/c1').mkdir(parents=True)
        with self.assertRaises(FileExistsError):
            rollout.run_batch(self.runs, self.root, evolution_id='e1', iteration=1,
                              runner='true', verify_only=False)

    def test_path_traversal_case_rejected(self):
        self.data['cases'][0]['id'] = '../escape'
        self.save()
        with self.assertRaises(ValueError):
            self.sync()
        self.assertFalse(self.runs.exists())

    def test_unknown_cost_round_trip_into_comparator(self):
        # End-to-end export -> comparator, with one ordinary failed candidate case.
        self.data['cases'] = [dict(id='t', split='train', prompt='training'),
                              dict(id='v1', split='validation', prompt='one'),
                              dict(id='v2', split='validation', prompt='two'),
                              dict(id='h', split='holdout', prompt='holdout')]
        self.save()
        for iteration, version, successes in ((1, 'v1', [False, False]), (2, 'v2', [True, False])):
            self.skill.write_text('fixture skill ' + version)
            self.sync(iteration=iteration, split='validation', skill_version=version)
            for case_id, success in zip(['v1', 'v2'], successes):
                record_case_outcome(self.runs, evolution_id='e1', iteration=iteration,
                                    case_id=case_id, success=success, critical_errors=0)
            payload = self.export(iteration=iteration, skill_version=version, split='validation')
            (self.root / f'{version}.json').write_text(json.dumps(payload))
        report_path = self.root / 'report.json'
        result = subprocess.run([sys.executable, str(SCRIPTS / 'aegis-skill-eval.py'), 'compare',
                                 '--manifest', str(self.dataset), '--baseline', str(self.root/'v1.json'),
                                 '--candidate', str(self.root/'v2.json'), '--output', str(report_path)],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(report_path.read_text())
        self.assertEqual(report['success_rate']['delta'], 0.5)
        self.assertFalse(report['cost']['complete'])
        self.assertEqual(report['trace_coverage']['candidate']['missing'], 2)
        self.assertIsNone(report['cost']['delta']['tokens'])
        self.assertFalse(report['publication_authorized'])


if __name__ == '__main__':
    unittest.main()
