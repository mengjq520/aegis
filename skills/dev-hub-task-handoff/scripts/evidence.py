"""Check local receipts for consistency. Authenticity requires the original tool result."""
import hashlib
import json
from pathlib import Path


def require(ok, message):
    if not ok:
        raise ValueError(message)


def text(value):
    return isinstance(value, str) and bool(value.strip())


def load(pointer):
    path = Path(pointer['ref'])
    require(path.is_absolute() and path.is_file(), 'MISSING_RECEIPT')
    data = path.read_bytes()
    require(hashlib.sha256(data).hexdigest() == pointer['sha256'], 'CHANGED_RECEIPT')
    value = json.loads(data.decode('utf-8-sig'))
    require(isinstance(value, dict), 'INVALID_RECEIPT')
    return value


def fingerprint(item):
    if 'sha256' in item:
        load(item)


def validate(record, action, after):
    require(record['action'] == action, 'ACTION_MISMATCH')
    for key in ('task', 'story', 'version'):
        require(text(record[key]), 'IDENTITY_MISSING')
    required = ['identity', 'source']
    if action not in ('design', 'requirement', 'dev-task'):
        required.append('authorization')
    if after:
        required.append('readback')
        require(record['readback']['task'] == record['task'], 'WRONG_TASK')
    for key in required:
        item = record['evidence'][key]
        require(item['label'] == '[已核实]' and text(item['ref']), 'UNVERIFIED_' + key)
        fingerprint(item)
