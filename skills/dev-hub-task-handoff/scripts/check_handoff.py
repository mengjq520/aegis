#!/usr/bin/env python3
"""Recheck the source and the whole successor batch. No API writes."""
import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_gate
import fields
from evidence import load, require, text, validate as verify_evidence


def action(links, name, owner, source, document=None, rejected=None):
    op = load(links[name])
    fields.subset(dict(task=owner['number'], type=owner['type'], version=source['version'],
                       story=source['story_number']), op)
    if rejected:
        # A rejected write is never a successful after gate.
        check_gate.validate(op, name)
        verify_evidence(op, name, True)
        fields.subset(dict(error=rejected, status=owner['status']), op['readback'])
    else:
        check_gate.validate(op, name, True)
    if document is not None:
        key = 'requirements.md' if source['type'] == 104 else 'technical-design.md'
        doc = op['recovery_manifest'][key]
        fields.subset(dict(sha256=document['sha256'], path=document['path'],
                           source_task=source['number']), doc)
    return op


def verify_source(record, warnings):
    src, links, doc = record['source'], record['actions'], record['document']
    require(text(src['product_no']), 'SOURCE_IDENTITY_MISSING')
    drafts = None
    if src['type'] == 104:
        action(links, 'requirement', src, src, doc)
        require(text(record['design_reason']), 'DESIGN_REASON_MISSING')
    else:
        require(src['type'] in fields.DESIGN, 'TASK_TRANSITION_INVALID')
        for name in ('design', 'writeback', 'upload'):
            action(links, name, src, src, doc)
        drafts = action(links, 'dev-task', src, src, doc)['drafts']

    error = record.get('completion_error')
    if error:
        require(type(src['status']) is int and src['status'] == 1 and (error == 'STRICT_MATCH_UNSUPPORTED' or (
            src['type'] in fields.DESIGN and error == 'PREDECESSOR_NOT_COMPLETED')), 'SOURCE_NOT_CLOSED')
        warnings.append(error)
    else:
        require(type(src['status']) is int and src['status'] == 2, 'SOURCE_NOT_CLOSED')
    close = action(links, 'close', src, src, doc, error)
    fields.subset(dict(status=src['status'], product_no=src['product_no']), close['readback'])
    ledger = action(links, 'workload', src, src, doc) if error else close
    if error:
        fields.subset({k: close['workload'][k] for k in ('date', 'activities', 'basis')}, ledger['workload'])
    dates = {ledger['workload']['date']}
    for item in record.get('history', []):
        earlier = action({'workload': item}, 'workload', src, src, doc)
        day = earlier['workload']['date']
        require(day not in dates and day < ledger['workload']['date'], 'DUPLICATE_OR_FUTURE_LEDGER')
        dates.add(day)
    return drafts


def verify_target(record, target, warnings):
    src, doc, links = record['source'], record['document'], target['actions']
    number = target['number']
    require(type(target['status']) is int, 'BAD_TARGET_STATUS')
    create = action(links, 'create', src, src, doc)
    fields.subset(dict(number=number), create['readback'])
    fields.subset(dict(product_no=src['product_no'], task_type=target['type'],
                       task_name=target['name'], task_description=target['description']), create['fields'])
    bind = action(links, 'bind', target, src)
    fields.subset(dict(product_no=src['product_no']), bind['readback'])
    error = target.get('start_error')
    if error:
        require(record.get('completion_error') and error == 'PREDECESSOR_NOT_COMPLETED'
                and target['status'] == 0, 'TARGET_NOT_ACTIVE')
        warnings.append('TARGET_PENDING_PREDECESSOR')
    start = action(links, 'start', target, src, rejected=error)
    fields.subset(dict(status=target['status']), start['readback'])
    fields.subset(dict(task=number, version=src['version'], story=src['story_number'],
                       sha256=doc['sha256'], status=target['status']), load(target['context_handoff']))


def check(record, release=False):
    warnings, errors, numbers = [], [], []
    try:
        drafts = verify_source(record, warnings)
        targets = record['targets']
        require(isinstance(targets, list) and targets, 'TARGETS_MISSING')
        if drafts is None:
            require(len(targets) == 1 and targets[0]['type'] in fields.DESIGN, 'TASK_TRANSITION_INVALID')
        else:
            expected = {draft['change']: draft for draft in drafts}
            require(len(expected) == len(targets) and set(expected) == {t['change'] for t in targets},
                    'INCOMPLETE_OR_DUPLICATE_BATCH')
        for target in targets:
            require(text(target['name']) and text(target['description']), 'TASK_DRAFT_MISSING')
            if drafts is not None:
                draft = expected[target['change']]
                fields.subset(dict(type=2, name=draft['name'], description=draft['description']), target)
            if release:
                require(target['number'] not in numbers, 'DUPLICATE_TASK')
                verify_target(record, target, warnings)
                numbers.append(target['number'])
    except (KeyError, ValueError, TypeError, OSError, AttributeError, OverflowError, RuntimeError) as exc:
        errors.append(str(exc))
    return {'phase': 'release' if release else 'before_create',
            'outcome': 'BLOCKED' if errors else ('CONTINUE_WITH_WARNINGS' if warnings else 'READY'),
            'errors': errors, 'warnings': list(dict.fromkeys(warnings)),
            'source_task_number': record.get('source', {}).get('number'),
            'target_task_numbers': numbers}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('receipt', type=Path)
    parser.add_argument('--release', action='store_true')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    try:
        record = json.loads(args.receipt.read_text(encoding='utf-8-sig'))
        result = check(record, args.release)
    except (OSError, ValueError, TypeError, AttributeError):
        result = {'outcome': 'BLOCKED', 'errors': ['INVALID_RECEIPT']}
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        temporary = args.output.with_name(args.output.name + f'.{os.getpid()}.tmp')
        temporary.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        temporary.replace(args.output)
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result['outcome'] in ('READY', 'CONTINUE_WITH_WARNINGS') else 2


if __name__ == '__main__':
    raise SystemExit(main())
