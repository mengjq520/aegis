from evidence import require, text

DESIGN = (102, 103, 106)
DELIVERY = ('modified_file', 'edit_description', 'suggestion', 'integrate_attention', 'self_test_desc')


def defaults(kind):
    if kind == 2:
        return dict(efficiency_type_name='AIGC-开发辅助【其他工具】',
                    template='Aegis ·【开发】常规需求开发')
    require(kind in DESIGN, 'BAD_TARGET_TYPE')
    return dict(is_review=0, review_remark='按用户指定采用 Aegis 技术方案设计流程，本任务不单独发起评审。',
                efficiency_type_name='aigcDesignOtherTools', template='Aegis ·【设计】技术方案设计')


def subset(expected, actual):
    for key, value in expected.items():
        require(type(actual[key]) is type(value) and actual[key] == value, 'FIELD_MISMATCH_' + key)


def validate(record, action, after, digest):
    kind = record['type']
    require(type(kind) is int and kind in (104, 2, *DESIGN), 'BAD_TASK_TYPE')
    result = record.get('readback', {})
    if action == 'requirement':
        require(kind == 104, 'NOT_REQUIREMENT')
    if action in ('design', 'writeback', 'upload', 'dev-task'):
        require(kind in DESIGN, 'NOT_DESIGN')
    if action == 'dev-task' and after:
        drafts = record['drafts']
        require(isinstance(drafts, list) and drafts and len({d['change'] for d in drafts}) == len(drafts), 'DUPLICATE_CHANGE')
        for draft in drafts:
            require(all(text(draft[k]) for k in ('change', 'name', 'description', 'acceptance')), 'EMPTY_DRAFT')
    if action in ('writeback', 'upload'):
        require(record['sha256'] == digest, 'SNAPSHOT_MISMATCH')
        if action == 'writeback':
            current = record['current_sha256']
            if record.get('reused'):
                require(current == digest, 'NOT_REUSABLE')
            require(isinstance(current, str) and (current in ('', digest) or text(record.get('overwrite_ref'))),
                    'OVERWRITE_UNKNOWN')
        else:
            require(record['field_sha256'] == digest, 'FIELD_NOT_VERIFIED')
        if after:
            require(result['sha256'] == digest, 'READBACK_MISMATCH')
            if action == 'upload':
                require(text(result['file_id']) and result['name'] == 'technical-design.md', 'ATTACHMENT')
    if action in ('close', 'workload', 'create') and kind in DESIGN:
        require(record['field_sha256'] == record['attachment_sha256'] == digest, 'WRITEBACK_NOT_READY')
    if action == 'close':
        require(kind != 2, 'USE_FINISH_DEVELOP_TASK')
        if after:
            require(result['status'] == 2, 'NOT_CLOSED')
    if action in ('release', 'finish'):
        require(kind == 2, 'NOT_DEVELOPMENT')
        values = record['fields']
        require(all(text(values[key]) for key in DELIVERY), 'DELIVERY_FIELDS')
        if action == 'finish':
            subset(values, record['confirmed_fields'])
            require(text(record['efficiency_type_name']), 'EFFICIENCY')
        if after:
            subset(values, result['fields'])
            if action == 'finish':
                require(result['status'] == 2, 'NOT_FINISHED')
    if action in ('intake', 'create'):
        fields = record['fields']
        target = fields['task_type']
        require(type(target) is int, 'BAD_TARGET_TYPE')
        subset(dict(story_num=record['story'], task_source='需求'), fields)
        require(all(text(fields[key]) for key in ('product_no', 'task_name', 'task_description', 'priority_name'))
                and fields['assignee_id'], 'INCOMPLETE_DRAFT')
        if action == 'intake':
            require(kind == target == 104 and record['task'] == record['story'], 'BAD_INTAKE')
        else:
            require((kind == 104 and target in DESIGN) or (kind in DESIGN and target == 2), 'TRANSITION')
            require(fields['pre_task_number'] == record['task'], 'PREDECESSOR')
            expected = defaults(target)
            expected.pop('template')
            subset(expected, fields)
        if after:
            require(text(result['number']) and result['number'] != record['task'], 'NO_NEW_TASK')
            expected = fields.copy()
            if target == 2:
                expected['efficiency_type_name'] = 'aigcAssistOtherTools'
            subset(expected, result['fields'])
    if action == 'bind':
        template = record['template']
        require(template['name'] == defaults(kind)['template'] and isinstance(template['taskTypes'], list)
                and kind in template['taskTypes'] and type(template['matches']) is int
                and text(template['flowCode']) and template['matches'] == 1, 'UNSUPPORTED_TEMPLATE')
        if after:
            require(result['flowCode'] == template['flowCode'], 'WRONG_BINDING')
    if action == 'start':
        if record.get('reused'):
            require(record['status'] == result['status'], 'REUSED_STATUS')
        else:
            require(type(record['status']) is int and record['status'] == 0, 'NOT_PENDING')
        if after:
            require(type(result['status']) is int and result['status'] in (1, 4), 'NOT_ACTIVE')
