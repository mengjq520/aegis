export const meta = {
  name: 'create-feature',
  description: '建立新功能（分析 → 实现 → 测试 → 审查）',
  whenToUse: '实现平台功能或资产变更',
  phases: [
    { title: '分析', detail: '需求与约束' },
    { title: '实现', detail: '最小改动' },
    { title: '测试', detail: 'test-workflows + eval' },
    { title: '审查', detail: 'code-reviewer' },
  ],
}

const featureName =
  typeof args === 'string' ? args : (args && args.feature_name) || '未命名功能'

phase('分析')
const analysis = await agent(
  '围绕「' + featureName + '」分析需求；遵循 CLAUDE.md policy。输出 JSON { goals, constraints, acceptance }',
  {
    label: 'feature:analyze',
    phase: '分析',
    schema: {
      type: 'object',
      properties: {
        goals: { type: 'array', items: { type: 'string' } },
        constraints: { type: 'array', items: { type: 'string' } },
        acceptance: { type: 'array', items: { type: 'string' } },
      },
      required: ['goals', 'constraints', 'acceptance'],
    },
  },
)

phase('实现')
const impl = await agent(
  '最小改动实现「' + featureName + '」。约束：' + JSON.stringify(analysis),
  { label: 'feature:implement', phase: '实现' },
)

phase('测试')
const testResult = await agent(
  '在项目根运行 python3 scripts/test-workflows.py 与 python3 scripts/run-eval.py，汇报结果。实现摘要：' + impl,
  { label: 'feature:test', phase: '测试' },
)

phase('审查')
const review = await agent(
  '按 agents/code-reviewer.md 审查改动，输出 P0/P1/P2。测试：' + testResult,
  { label: 'feature:review', phase: '审查', agentType: 'code-reviewer' },
)

return { featureName, analysis, review }
