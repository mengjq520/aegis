export const meta = {
  name: 'aegis-code-review',
  description: '并行多维审查（质量/安全/性能）+ 对抗验证',
  whenToUse: '审查 git diff 或指定路径',
  phases: [
    { title: 'Review', detail: '并行 quality / security / performance' },
    { title: 'Verify', detail: '对抗性验证每条发现' },
  ],
}

const target = typeof args === 'string' ? args : (args && args.target) || '当前 git diff 与 staged 变更'

const FINDINGS = {
  type: 'object',
  properties: {
    findings: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          level: { type: 'string' },
          file: { type: 'string' },
          line: { type: 'string' },
          title: { type: 'string' },
          detail: { type: 'string' },
        },
        required: ['level', 'file', 'title', 'detail'],
      },
    },
  },
  required: ['findings'],
}

const VERDICT = {
  type: 'object',
  properties: {
    isReal: { type: 'boolean' },
    reason: { type: 'string' },
  },
  required: ['isReal', 'reason'],
}

const REVIEWERS = [
  { key: 'quality', file: 'agents/code-reviewer.md' },
  { key: 'security', file: 'agents/security-reviewer.md' },
  { key: 'perf', file: 'agents/performance-reviewer.md' },
]

phase('Review')
const reviews = await parallel(
  REVIEWERS.map((d) => () =>
    agent(
      '严格按 ' + d.file + ' 审查。目标：' + target + '。只输出 JSON findings。',
      {
        label: 'review:' + d.key,
        phase: 'Review',
        schema: FINDINGS,
      },
    ),
  ),
)

const allFindings = reviews.flatMap((r) => (r && r.findings ? r.findings : []))

phase('Verify')
const verified = await parallel(
  allFindings.map((f) => () =>
    agent(
      '对抗性验证此发现是否成立，倾向 refute：' +
        f.title +
        ' @ ' +
        f.file +
        ' — ' +
        f.detail,
      {
        label: 'verify:' + (f.file || 'unknown'),
        phase: 'Verify',
        schema: VERDICT,
      },
    ).then((v) => (v && v.isReal ? { ...f, verdict: v } : null)),
  ),
)

const confirmed = verified.filter(Boolean)
log('确认问题数: ' + confirmed.length)
return { target, confirmed }
