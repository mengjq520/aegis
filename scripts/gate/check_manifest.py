#!/usr/bin/env python3
"""Validate a recovery_manifest.json before design or write-back consumes it.

Shape (principle-one-source):
{
  "run": "当前运行编号",
  "task": {"number": "T-design", "type": 103},
  "requirement": {"story_number": "S-1", "target_version": "v1.2"},
  "adopted": {
    "requirements": {"path": "/abs/requirements.md", "sha256": "...", "source": "来源任务或运行"},
    "design": {"path": "/abs/technical-design.md", "sha256": "...", "source": "..."}   # 写回阶段必填
  },
  "excluded": [{"path": "/abs/x.md", "status": "INVALID", "reason": "与权威需求矛盾的具体点"}],
  "validity_basis": "有效性依据"
}
Exit 0 = READY, 2 = BLOCKED. The checker proves consistency, not that the inputs are true.
"""
import argparse
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import blocked, finish, load_json  # noqa: E402

EXPECTED_NAME = {'requirements': 'requirements.md', 'design': 'technical-design.md'}


def nonempty_text(value):
    return isinstance(value, str) and bool(value.strip())


def has_blocking_row(data):
    try:
        text = data.decode('utf-8')
    except UnicodeError:
        return False
    fence = False
    for raw in text.splitlines():
        s = raw.strip()
        if s.startswith(('```', '~~~')):
            fence = not fence
            continue
        if not fence and s.startswith('|'):
            cells = [c.strip() for c in s.strip('|').split('|')]
            if any('待确认（阻塞）' in c for c in cells):
                return True
    return False


def check(m, require_design=False):
    errors = []
    for key in ('run', 'validity_basis'):
        if not isinstance(m.get(key), str) or not m[key].strip():
            errors.append(f'MISSING_{key.upper()}')
    task, req = m.get('task'), m.get('requirement')
    if not isinstance(task, dict) or not nonempty_text(task.get('number')) or task.get('type') not in (102, 103, 106):
        errors.append('TASK_IDENTITY_INVALID')
    if not isinstance(req, dict) or not nonempty_text(req.get('story_number')) or not nonempty_text(req.get('target_version')):
        errors.append('REQUIREMENT_IDENTITY_INVALID')
    adopted = m.get('adopted') if isinstance(m.get('adopted'), dict) else {}
    adopted_paths = set()
    for kind, name in EXPECTED_NAME.items():
        entry = adopted.get(kind)
        if entry is None:
            if kind == 'requirements' or require_design:
                errors.append(f'ADOPTED_{kind.upper()}_MISSING')
            continue
        try:
            path = Path(entry['path'])
            if not path.is_absolute() or path.name != name or not path.is_file():
                raise ValueError
            data = path.read_bytes()
            if not data.strip() or hashlib.sha256(data).hexdigest() != entry['sha256']:
                raise ValueError
            if not nonempty_text(entry.get('source')):
                raise ValueError
            adopted_paths.add(path.resolve())
            if (kind == 'requirements' or require_design) and has_blocking_row(data):
                errors.append(f'ADOPTED_{kind.upper()}_BLOCKED')
        except (KeyError, TypeError, ValueError, OSError, RuntimeError):
            errors.append(f'ADOPTED_{kind.upper()}_INVALID')
    excluded = m.get('excluded')
    if not isinstance(excluded, list):
        errors.append('EXCLUDED_NOT_LIST')
    else:
        for item in excluded:
            if (not isinstance(item, dict) or item.get('status') != 'INVALID'
                    or not nonempty_text(item.get('path')) or not nonempty_text(item.get('reason'))):
                errors.append('EXCLUDED_ENTRY_INVALID')
            else:
                try:
                    if Path(item['path']).resolve() in adopted_paths:
                        errors.append('ADOPTED_ARTIFACT_ALSO_EXCLUDED')
                except (OSError, RuntimeError, ValueError):
                    errors.append('EXCLUDED_ENTRY_INVALID')
    return errors


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('manifest', type=Path)
    ap.add_argument('--require-design', action='store_true', help='write-back stage: technical-design.md must be adopted')
    ap.add_argument('--output', type=Path)
    a = ap.parse_args()
    m = load_json(a.manifest)
    if m is None:
        return blocked('INVALID_MANIFEST', a.output)
    return finish(check(m, a.require_design), output=a.output)


if __name__ == '__main__':
    raise SystemExit(main())
