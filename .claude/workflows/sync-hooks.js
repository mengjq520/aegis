export const meta = {
  name: 'sync-hooks',
  description: '校验 hooks 与 settings.json',
  whenToUse: '修改 hooks 或 settings.json 后',
  phases: [
    { title: 'Check', detail: 'test-workflows --hooks-only' },
    { title: 'Report', detail: '修复建议' },
  ],
}

phase('Check')
const check = await agent(
  '执行 python3 scripts/test-workflows.py --hooks-only，返回 JSON { passed, errors, warnings }',
  {
    label: 'hooks:check',
    phase: 'Check',
    schema: {
      type: 'object',
      properties: {
        passed: { type: 'boolean' },
        errors: { type: 'array', items: { type: 'string' } },
        warnings: { type: 'array', items: { type: 'string' } },
      },
      required: ['passed', 'errors', 'warnings'],
    },
  },
)

phase('Report')
return await agent(
  '根据 hooks 校验写中文报告：' + JSON.stringify(check),
  { label: 'hooks:report', phase: 'Report' },
)
