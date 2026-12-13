"""Local receipt checks. No network access or task writes."""
import argparse
import json
from pathlib import Path

import evidence
import fields
import manifest
import workload

ACTIONS = ('requirement', 'intake', 'design', 'dev-task', 'writeback', 'upload',
           'close', 'workload', 'create', 'bind', 'start', 'release', 'finish')


def validate(record, action, after=False):
    snapshot = evidence.validate(record, action, after)
    if after:
        evidence.require(not record['readback'].get('error'), 'ACTION_ERROR')
    digest = None
    if action in ('requirement', 'design', 'dev-task', 'writeback', 'upload', 'close', 'create') or (
            action == 'workload' and record['type'] != 2):
        needs_design = record['type'] in fields.DESIGN and (action != 'design' or after)
        digest = manifest.validate(record, needs_design)
        evidence.require(snapshot['document_sha256'] == digest, 'EVIDENCE_DOCUMENT_MISMATCH')
    fields.validate(record, action, after, digest)
    if action in ('close', 'finish', 'workload'):
        workload.validate(record, after)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='phase', required=True)
    commands.add_parser('defaults').add_argument('kind', type=int, choices=(2, *fields.DESIGN))
    for phase in ('before', 'after'):
        cmd = commands.add_parser(phase)
        cmd.add_argument('action', choices=ACTIONS)
        cmd.add_argument('receipt', type=Path)
    args = parser.parse_args()
    if args.phase == 'defaults':
        print(json.dumps(fields.defaults(args.kind), ensure_ascii=False))
        return 0
    try:
        record = json.loads(args.receipt.read_text(encoding='utf-8'))
        validate(record, args.action, args.phase == 'after')
    except (KeyError, ValueError, TypeError, OSError, AttributeError, OverflowError, RuntimeError) as exc:
        print(json.dumps(dict(outcome='BLOCKED', error=str(exc)), ensure_ascii=False))
        return 2
    print(json.dumps(dict(outcome='READY', phase=args.phase, action=args.action)))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
