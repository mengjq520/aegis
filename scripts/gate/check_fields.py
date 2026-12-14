#!/usr/bin/env python3
"""Validate the fields of a newly created development task against gate_config.json.

Input JSON:
{"task_type": 2, "efficiency_method": "...",
 "flow": {"name": "...", "flowCode": "...", "supported_task_types": [2]},
 "binding_readback": "回执定位"  # 或 "binding_readback_unavailable": "无法回读的原因"}
Exit 0 = READY, 2 = BLOCKED.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import blocked, finish, load_json  # noqa: E402

CONFIG = Path(__file__).resolve().parent / 'gate_config.json'


def check(rec, cfg):
    errors = []
    want = cfg['dev_task']
    if rec.get('task_type') != want['task_type']:
        errors.append('TASK_TYPE_MISMATCH')
    if rec.get('efficiency_method') != want['efficiency_method']:
        errors.append('EFFICIENCY_METHOD_MISMATCH')
    flow = rec.get('flow') if isinstance(rec.get('flow'), dict) else {}
    if flow.get('name') != want['execution_template']:
        errors.append('EXECUTION_TEMPLATE_MISMATCH')
    if not flow.get('flowCode'):
        errors.append('FLOW_CODE_MISSING')
    if want['task_type'] not in (flow.get('supported_task_types') or []):
        errors.append('FLOW_TASK_TYPE_UNSUPPORTED')
    if not rec.get('binding_readback') and not rec.get('binding_readback_unavailable'):
        errors.append('BINDING_READBACK_MISSING')
    return errors


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('record', type=Path)
    ap.add_argument('--config', type=Path, default=CONFIG)
    ap.add_argument('--output', type=Path)
    a = ap.parse_args()
    rec = load_json(a.record)
    try:
        cfg = json.loads(a.config.read_text(encoding='utf-8'))
        cfg['dev_task']['task_type']
    except (OSError, ValueError, KeyError, TypeError):
        return blocked('INVALID_CONFIG', a.output)
    if rec is None:
        return blocked('INVALID_RECORD', a.output)
    return finish(check(rec, cfg), output=a.output)


if __name__ == '__main__':
    raise SystemExit(main())
