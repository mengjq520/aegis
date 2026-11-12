"""Structural checks only; no platform calls and no task-level effect claim."""
from pathlib import Path
import copy
import difflib
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import tempfile
import yaml
import jsonschema

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
TARGETS = ('dev-design', 'design-delivery', 'task-completion')
spec = importlib.util.spec_from_file_location('harness', ROOT / 'skills/scripts/aegis_harness.py')
harness = importlib.util.module_from_spec(spec)
spec.loader.exec_module(harness)


def hashes(folder):
    return {p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(folder.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and p.suffix != '.pyc'}


def main():
    report = {'kind': 'structure_only', 'decision': 'PendingEvaluation',
              'publication_authorized': False, 'business_benefit_claimed': False}
    errors, warnings = [], []
    with tempfile.TemporaryDirectory(prefix='aegis-design-chain-') as temp:
        temp_root = Path(temp)
        for name in TARGETS:
            package = ROOT / 'maintainer/eval' / name / 'chain-20261108'
            shutil.copytree(package / 'candidate', temp_root / 'skills' / name)
            assert hashes(package / 'baseline') == hashes(ROOT / 'skills' / name), f'Live source changed: {name}'
            for md in (package / 'candidate').rglob('*.md'):
                content = md.read_text()
                if md.name == 'SKILL.md':
                    yaml.safe_load(content.split('---', 2)[1])
                for link in re.findall(r'\]\(([^)]+)\)', content):
                    if '://' in link or link.startswith(('#', '/')):
                        continue
                    target = link.split('#', 1)[0]
                    if target and not (md.parent / target).exists():
                        errors.append(f'Missing relative link: {md.relative_to(ROOT)} -> {link}')
            diffs = []
            old, new = hashes(package / 'baseline'), hashes(package / 'candidate')
            for rel in sorted(set(old) | set(new)):
                if old.get(rel) == new.get(rel):
                    continue
                left, right = package / 'baseline' / rel, package / 'candidate' / rel
                a = left.read_text().splitlines(True) if left.exists() else []
                b = right.read_text().splitlines(True) if right.exists() else []
                diffs.extend(difflib.unified_diff(a, b, fromfile=f'baseline/{rel}', tofile=f'candidate/{rel}'))
            (package / 'proposal.diff').write_text(''.join(diffs))
            (package / 'baseline-sha256.json').write_text(json.dumps(old, indent=2) + '\n')
            (package / 'candidate-sha256.json').write_text(json.dumps(new, indent=2) + '\n')
        harness.check_skills(temp_root, {'core': [], 'optional': ['dev-design', 'design-delivery'],
                                         'extension': ['task-completion']}, errors, warnings)
    workflow = yaml.safe_load((HERE / 'integration/design-task.yml').read_text())
    assert workflow['status'] == 'PendingEvaluation'
    assert len(workflow['steps']) == 6
    schema = json.loads((HERE / 'integration/handoff.schema.json').read_text())
    jsonschema.Draft202012Validator.check_schema(schema)
    validator = jsonschema.Draft202012Validator(schema)
    valid = {'task_no': 'T-example', 'requirement_id': 'R-example', 'product_no': 'P-example',
             'task_title': '概要设计：报表导出', 'requirement_title': '报表导出需求',
             'design_type': '概要设计', 'artifact_path': '/fixture/design.md', 'diagram_paths': [],
             'design_revision': None, 'self_check': {'status': 'ready_for_review', 'open_issues': []},
             'acceptance': None}
    validator.validate(valid)
    approved = copy.deepcopy(valid)
    approved['acceptance'] = {'status': 'accepted', 'evidence_path': '/fixture/review.md',
                              'artifact_identity': 'fixture-revision'}
    validator.validate(approved)
    invalid = []
    for key in ('task_no', 'requirement_id', 'artifact_path', 'acceptance'):
        case = copy.deepcopy(valid)
        del case[key]
        invalid.append(case)
    case = copy.deepcopy(valid); case['design_type'] = 'delivery'; invalid.append(case)
    case = copy.deepcopy(valid); case['self_check']['status'] = 'APPROVED'; invalid.append(case)
    case = copy.deepcopy(approved); case['acceptance']['status'] = 'ready_for_review'; invalid.append(case)
    case = copy.deepcopy(approved); del case['acceptance']['evidence_path']; invalid.append(case)
    for index, case in enumerate(invalid):
        if not list(validator.iter_errors(case)):
            errors.append(f'Invalid handoff accepted: case {index}')
    report.update({'candidate_contract_errors': errors, 'candidate_contract_warnings': warnings,
                   'schema_cases': {'valid': 2, 'invalid_rejected': len(invalid)},
                   'live_skills_unchanged': True,
                   'workflow_yaml': 'pass', 'relative_links': 'checked'})
    result = subprocess.run(['python3', 'skills/scripts/aegis_harness.py', 'validate'],
                            cwd=ROOT, text=True, capture_output=True)
    (HERE / 'repository-harness.log').write_text(result.stdout + result.stderr)
    report['repository_harness'] = {'exit_code': result.returncode, 'log': 'repository-harness.log'}
    report['candidate_structure'] = 'PASS' if not errors and not warnings else 'FAIL'
    report['limitations'] = ['No real paired task evaluation', 'No platform API calls',
                             'Missing live backfill adapter', 'Worklog/config query bindings unverified']
    (HERE / 'validation.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return bool(errors or warnings)


if __name__ == '__main__':
    raise SystemExit(main())
