def require(ok, message):
    if not ok:
        raise ValueError(message)


def text(value):
    return isinstance(value, str) and bool(value.strip())


def validate(record, action, after):
    require(record['action'] == action, 'ACTION_MISMATCH')
    for key in ('task', 'story', 'version'):
        require(text(record[key]), 'IDENTITY_MISSING')
    required = ['identity', 'source']
    if action not in ('design', 'requirement', 'dev-task'):
        required.append('authorization')
    if after:
        required.append('readback')
    proof = record['evidence']
    for key in required:
        item = proof[key]
        require(item['label'] == '[已核实]' and text(item['ref']), 'UNVERIFIED_' + key)
    if after:
        require(record['readback']['task'] == record['task'], 'WRONG_TASK')
