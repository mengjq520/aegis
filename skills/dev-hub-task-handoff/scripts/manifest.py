import hashlib
import re
from pathlib import Path

from evidence import require, text


def validate(record, design_required):
    manifest = record['recovery_manifest']
    require(text(manifest['run']) and isinstance(manifest['excluded'], list), 'MANIFEST_INVALID')
    for key in ('task', 'story', 'version'):
        require(record[key] == manifest[key], 'MANIFEST_IDENTITY')
    excluded = set()
    for entry in manifest['excluded']:
        require(text(entry['reason']), 'EXCLUSION_REASON')
        excluded.add(Path(entry['path']).resolve())
    names = ['requirements.md']
    if design_required:
        names.append('technical-design.md')
    for name in names:
        doc = manifest[name]
        path = Path(doc['path'])
        require(path.is_absolute() and path.name == name and path.is_file()
                and path.resolve() not in excluded, 'INVALID_SOURCE')
        require(doc['final'] is True and text(doc['source_task']) and text(doc['basis'])
                and doc['story'] == record['story'] and doc['version'] == record['version'],
                'SOURCE_NOT_FINAL')
        data = path.read_bytes()
        require(hashlib.sha256(data).hexdigest() == doc['sha256'], 'SOURCE_CHANGED')
        body = data.decode('utf-8-sig').strip()
        require(body and body.lower() not in ('todo', 'tbd', '占位', '待补充', '...'), 'EMPTY_SOURCE')
        require(not re.search(r'\|[ \t*_]*待确认\s*[（(]阻塞[）)][ \t*_]*(?:\||$)', body, re.M), 'BUSINESS_BLOCKED')
    return manifest[names[-1]]['sha256']
