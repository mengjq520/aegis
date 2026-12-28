#!/usr/bin/env python3
"""Validate read-back evidence before task creation or stage release. No API writes."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path

TRANSITIONS = {104: {102, 103, 106}, 102: {2}, 103: {2}, 106: {2}}


def check(record, release=False):
    errors = []
    warnings = []
    source = record.get('source', {})
    target = record.get('target', {})
    evidence = record.get('evidence', {})
    if not all(isinstance(x, dict) for x in (source, target, evidence)):
        return {'outcome': 'BLOCKED', 'errors': ['INVALID_RECEIPT']}
    if target.get('type') not in TRANSITIONS.get(source.get('type'), set()):
        errors.append('TASK_TRANSITION_INVALID')
    if not source.get('number') or not source.get('story_number') or not source.get('product_no'):
        errors.append('SOURCE_IDENTITY_MISSING')
    completion_error = evidence.get('completion_error')
    predecessor_close_block = (completion_error == 'PREDECESSOR_NOT_COMPLETED'
                               and source.get('type') in (102, 103, 106))
    continue_after_close_rejection = completion_error in (
        'STRICT_MATCH_UNSUPPORTED', 'PREDECESSOR_NOT_COMPLETED')
    if completion_error == 'PREDECESSOR_NOT_COMPLETED' and not predecessor_close_block:
        continue_after_close_rejection = False
    if continue_after_close_rejection:
        warnings.append(completion_error)
    if (source.get('status') != 2 and not (continue_after_close_rejection and source.get('status') == 1)) or not evidence.get('source_readback'):
        errors.append('SOURCE_NOT_CLOSED')
    workload = record.get('workload', {})
    activities = workload.get('activities', [])
    try:
        hours = [float(x['hours']) for x in activities]
        if not activities or any(not x.get('description') for x in activities) or any(not 0 < h <= 24 for h in hours):
            raise ValueError()
        total = sum(hours)
        registered = float(workload['registered_hours'])
        if not math.isfinite(total) or not math.isfinite(registered) or not 0 <= registered <= total or abs(total - registered) > 0.001:
            errors.append('WORKLOAD_NOT_RECONCILED')
        if workload.get('basis') not in ('measured_active_time', 'activity_estimate'):
            errors.append('WORKLOAD_BASIS_INVALID')
    except (KeyError, TypeError, ValueError, OverflowError, AttributeError):
        errors.append('WORKLOAD_INPUT_INVALID')
    if not evidence.get('workload_readback'):
        errors.append('WORKLOAD_READBACK_MISSING')
    document = record.get('document', {})
    try:
        path = Path(document['path'])
        expected_name = 'requirements.md' if source.get('type') == 104 else 'technical-design.md'
        if not path.is_absolute() or path.name != expected_name or not path.is_file():
            raise ValueError()
        content = path.read_bytes()
        if not content.strip() or hashlib.sha256(content).hexdigest() != document['sha256']:
            raise ValueError()
        fence = False
        for raw in content.decode('utf-8', errors='replace').splitlines():
            s = raw.strip()
            if s.startswith(('```', '~~~')):
                fence = not fence
                continue
            if not fence and s.startswith('|') and any('待确认（阻塞）' in c.strip() for c in s.strip('|').split('|')):
                errors.append('SOURCE_DOCUMENT_BLOCKED')
                break
    except (KeyError, TypeError, ValueError, OSError):
        errors.append('SOURCE_DOCUMENT_MISMATCH')
    if source.get('type') != 104 and evidence.get('design_writeback') != 'READY':
        errors.append('DESIGN_WRITEBACK_NOT_READY')
    if not target.get('name') or not target.get('description'):
        errors.append('TASK_DRAFT_MISSING')
    if release:
        pending_predecessor = (continue_after_close_rejection and target.get('status') == 0
                               and evidence.get('start_error') == 'PREDECESSOR_NOT_COMPLETED')
        if pending_predecessor:
            warnings.append('TARGET_PENDING_PREDECESSOR')
        if not target.get('number') or (target.get('status') not in (1, 4) and not pending_predecessor):
            errors.append('TARGET_NOT_ACTIVE')
        if target.get('pre_task_number') != source.get('number'):
            errors.append('PREDECESSOR_MISMATCH')
        if target.get('story_number') != source.get('story_number') or target.get('product_no') != source.get('product_no'):
            errors.append('TARGET_IDENTITY_MISMATCH')
        if not evidence.get('target_readback') or not evidence.get('context_handoff'):
            errors.append('TARGET_HANDOFF_UNCONFIRMED')
    return {'phase': 'release' if release else 'before_create',
            'outcome': 'BLOCKED' if errors else ('CONTINUE_WITH_WARNINGS' if warnings else 'READY'),
            'errors': list(dict.fromkeys(errors)), 'warnings': warnings,
            'source_task_number': source.get('number'), 'target_task_number': target.get('number')}


import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('receipt', help='Path to transient task-handoff.json, or "-" to read from stdin')
    parser.add_argument('--release', action='store_true')
    parser.add_argument('--output', type=Path)
    parser.add_argument('--keep-input', action='store_true', help='Do not auto-remove transient input file after --release passes')
    args = parser.parse_args()
    receipt_path = None if args.receipt == '-' else Path(args.receipt)
    try:
        raw = sys.stdin.read() if receipt_path is None else receipt_path.read_text(encoding='utf-8')
        record = json.loads(raw)
        result = check(record, args.release)
    except (OSError, ValueError, TypeError, AttributeError):
        result = {'outcome': 'BLOCKED', 'errors': ['INVALID_RECEIPT']}
    passed = result['outcome'] in ('READY', 'CONTINUE_WITH_WARNINGS')
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        temporary = args.output.with_name(args.output.name + f'.{os.getpid()}.tmp')
        temporary.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        temporary.replace(args.output)
    if args.release and passed and receipt_path is not None and not args.keep_input:
        try:
            receipt_path.unlink(missing_ok=True)
        except OSError:
            pass
    print(json.dumps(result, ensure_ascii=False))
    return 0 if passed else 2


if __name__ == '__main__':
    raise SystemExit(main())
