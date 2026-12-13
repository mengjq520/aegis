import hashlib
import re
from pathlib import Path

from evidence import require, text


def check_design_header(body, record, doc):
    labels = {102: '概要设计', 103: '详细设计', 106: '架构设计'}
    label = labels[record['type']]
    header = re.split(r'^(?:---|## .*)[ \t]*$', body, maxsplit=1, flags=re.M)[0]
    require(header.splitlines()[0].strip() == '# ' + label + '说明书', 'DESIGN_TITLE')
    expected = {'设计类型': f"{record['type']} {label}", '设计任务': record['task'],
                '需求编号': record['story'], '目标版本': record['version']}
    require(doc['source_task'] == record['task'], 'DESIGN_SOURCE_TASK')
    for key, value in expected.items():
        found = re.findall(rf'^- {key}[：:]([^\n]*)$', header, re.M)
        require([v.strip() for v in found] == [value], 'DESIGN_HEADER_' + key)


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
        if name == 'technical-design.md':
            check_design_header(body, record, doc)
        require(not re.search(r'\|[ \t*_]*待确认\s*[（(]阻塞[）)][ \t*_]*(?:\||$)', body, re.M), 'BUSINESS_BLOCKED')
    return manifest[names[-1]]['sha256']
