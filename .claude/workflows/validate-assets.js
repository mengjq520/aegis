export const meta = {
  name: 'validate-assets',
  description: 'Schema 校验（脚本门禁 + 报告）',
  whenToUse: '验证平台资产合规',
  phases: [
    { title: 'Gate', detail: '运行 test-workflows.py' },
    { title: 'Scan', detail: 'SCHEMA 扫描' },
    { title: 'Report', detail: '中文报告' },
  ],
}

phase('Gate')
const gate = await agent(
  '在项目根执行 python3 scripts/test-workflows.py，原样汇报退出码与终端输出要点。',
  { label: 'validate:gate', phase: 'Gate' },
)

phase('Scan')
const scan = await agent(
  '阅读 SCHEMA.md。扫描 agents/ 与 skills/ frontmatter，返回 JSON { errors, warnings, passed }。门禁结果：' + gate,
  {
    label: 'schema-scan',
    phase: 'Scan',
    schema: {
      type: 'object',
      properties: {
        errors: { type: 'array', items: { type: 'object' } },
        warnings: { type: 'array', items: { type: 'object' } },
        passed: { type: 'number' },
      },
      required: ['errors', 'warnings', 'passed'],
    },
  },
)

phase('Report')
const report = await agent(
  '根据门禁与扫描写中文校验报告：' + JSON.stringify(scan),
  { label: 'schema-report', phase: 'Report' },
)

return report
