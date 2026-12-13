"""Check local snapshots for consistency. Authenticity requires the original tool result."""
import hashlib
import json
from datetime import datetime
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


def instant(value):
    stamp = datetime.fromisoformat(value.replace('Z', '+00:00'))
    require(stamp.utcoffset() is not None, 'TIME_ZONE_REQUIRED')
    return stamp


def validate(record, action, after):
    require(record['action'] == action, 'ACTION_MISMATCH')
    for key in ('task', 'story', 'version'):
        require(text(record[key]), 'IDENTITY_MISSING')
    proof = record['evidence']
    require(proof['label'] == '[已核实]', 'UNVERIFIED_EVIDENCE')
    snapshot = load(proof)
    for key in ('task', 'story', 'version', 'type', 'action'):
        require(snapshot[key] == record[key], 'WRONG_EVIDENCE_' + key)
    require(text(snapshot['source']), 'SOURCE_MISSING')
    local = action in ('design', 'requirement', 'dev-task')
    reuse = record.get('reused', False)
    require(type(reuse) is bool and snapshot.get('reused', False) is reuse, 'REUSE_MISMATCH')
    if reuse:
        require(after and action in ('create', 'bind', 'start', 'close', 'workload', 'writeback', 'upload'), 'READ_ONLY_REUSE')
    if not local and not reuse:
        require(text(snapshot['authorization']), 'AUTHORIZATION_MISSING')
    if after:
        require(record['readback']['task'] == record['task'], 'WRONG_TASK')
        require(snapshot['readback'] == record['readback'], 'READBACK_EVIDENCE_MISMATCH')
        observed = instant(snapshot['observed_at'])
        if not local and not reuse:
            require(observed >= instant(snapshot['written_at']), 'STALE_READBACK')
        if action == 'dev-task':
            require(snapshot['drafts'] == record['drafts'], 'DRAFTS_CHANGED')
    return snapshot
