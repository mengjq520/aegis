---
name: differential-review
type: skill
description: >
  对代码差异做证据化安全审查（PR/commit/diff）。触发：差异审查、安全差异审查、review this diff。
  非安全的变更影响/爆炸半径走 graph-navigate；质量/性能审查走 /code-review。
version: 2.0.0
status: stable
responsibility: 对指定代码差异生成证据化安全审查报告
targets: [claude]
tier: extension
risk: medium
triggers:
  - differential-review
  - 差异审查
  - 安全差异审查
  - differential security review
  - review this diff
dependencies:
  mcp: []
inputs:
  - name: diff_range
    required: false
    description: PR / commit range / working tree diff；缺省时由 git 状态推导
  - name: focus
    required: false
    description: 可选关注面（auth、crypto、外部调用等）
outputs:
  - name: security_report
    format: markdown
    description: 含证据、爆炸半径与严重级别的差异安全审查报告文件
boundaries:
  - 默认产出报告，不直接修改业务代码（除非用户明确要求修复）
  - 发现必须有证据（路径、行号、攻击场景）；禁止无依据臆测
  - 不替代正式安全审计或合规签字流程
  - 非安全的调用链/影响面分析交给 graph-navigate
failure_codes:
  - code: EMPTY_DIFF
    meaning: 无可审查的变更
  - code: HISTORY_UNAVAILABLE
    meaning: git 历史不足以支撑回归比对
  - code: SCOPE_TOO_LARGE
    meaning: 变更范围过大，需拆分或明确 focus
gates:
  - none
allowed-tools: Read Write Grep Glob Bash
tags: [security, review, differential, git, java]
updated: 2026-08-25
---

# 差异安全审查

针对 PR、commit、diff 的安全审查，聚焦回归与差异引入的风险。

## 核心原则

1. **风险优先**：聚焦鉴权、加密、外部调用、敏感数据流转
2. **证据驱动**：每条发现必须有 git 历史、行号、攻击场景支撑
3. **自适应**：按代码库规模分级（SMALL/MEDIUM/LARGE）
4. **诚实**：明确说明覆盖边界与置信度
5. **产出导向**：始终生成完整 markdown 报告文件

---

## 常见借口（禁止跳过）

| 借口                         | 为什么错             | 正确做法                        |
| ---------------------------- | -------------------- | ------------------------------- |
| "PR 很小，快速过一遍"        | Heartbleed 只有 2 行 | 按风险分级，不按大小            |
| "我熟悉这个代码库"           | 熟悉产生盲区         | 先建立基线上下文                |
| "查 git 历史太费时间"        | 历史揭示回归         | 永远不跳过 Phase 1              |
| "爆炸半径一目了然"           | 会漏掉传递调用方     | 量化计算                        |
| "没测试不关我事"             | 缺测试 = 风险升高    | 报告标记，提升严重级            |
| "只是重构，无安全影响"       | 重构破坏不变量       | 先按 HIGH 分析直到证伪          |
| "我口头说明就行"             | 无产出 = 发现丢失    | 始终写报告                      |

---

## 工作流总览

```
预分析 → Phase 0: 分诊 → Phase 1: 代码分析 → Phase 2: 测试覆盖
    ↓              ↓                    ↓                        ↓
Phase 3: 爆炸半径 → Phase 4: 深度上下文 → Phase 5: 对抗 → Phase 6: 报告
```

---

## 决策树

**开始审查？**

```
├─ 需要逐步方法论？
│  └─ 读：references/methodology.md
│     （预分析 + Phase 0-4：分诊、代码分析、测试覆盖、爆炸半径）
│
├─ 分析 HIGH 风险变更？
│  └─ 读：references/adversarial.md
│     （Phase 5：攻击者建模、利用场景、可利用性评级）
│
├─ 写最终报告？
│  └─ 读：references/reporting.md
│     （Phase 6：报告结构、模板、格式规范）
│
├─ 找特定漏洞模式？
│  └─ 读：references/patterns.md
│     （回归、SQL 注入、XXE、越权、反序列化等）
│
└─ 只做快速分诊？
   └─ 用 references/methodology.md 的 Phase 0 分诊
```

---

## 质量清单

交付前：

- [ ] 所有变更文件已分析
- [ ] 被删除的安全代码已 git blame
- [ ] HIGH 风险已计算爆炸半径
- [ ] 攻击场景具体（非泛化）
- [ ] 发现引用了具体行号 + commit
- [ ] 报告文件已生成
- [ ] 已通知用户摘要

---

## 使用示例

### 快速分诊（小 PR）

```
输入：5 个文件 PR，2 个 HIGH 风险文件
策略：用 Phase 0 分诊（见 references/methodology.md）
1. 逐文件分级风险（2 HIGH、3 LOW）
2. 只聚焦 2 个 HIGH 文件
3. 对删除代码 git blame
4. 生成精简报告
耗时：约 30 分钟
```

### 标准审查（中等代码库）

```
输入：80 个文件，12 处 HIGH 风险变更
策略：FOCUSED（见 references/methodology.md）
1. HIGH 风险文件走全流程
2. MEDIUM 做表面扫描
3. 跳过 LOW 风险文件
4. 完整报告含全部分节
耗时：约 3-4 小时
```

### 深度审计（大型关键变更）

```
输入：450 个文件，鉴权系统重写
策略：SURGICAL
1. 从仓库证据建立基线不变量与信任边界
2. 仅对鉴权变更深度分析
3. 爆炸半径分析
4. 对抗建模
5. 完整报告
耗时：约 6-8 小时
```

---

## 不适用场景

- **全新代码**（无基线可比）
- **仅文档变更**（无安全影响）
- **格式化 / lint**（纯样式变更）
- **用户明确只要快速摘要**（用户自担风险）

这些情况改走常规 code review。

---

## 红旗（停下深查）

**立即升级信号：**

- 从 "security"、"CVE"、"fix" commit 删除的代码
- 权限注解删除（`@PreAuthorize`、`@RequiresPermissions`）、方法 public 化
- 校验被删除且无替代
- 新增外部调用且无校验
- 高爆炸半径（50+ 调用方）+ HIGH 风险变更

这些模式即使快速分诊也必须做对抗分析。

---

## 最佳实践

**要：**

- 对删除代码先 git blame
- 尽早算爆炸半径以定优先级
- 生成具体攻击场景
- 引用具体行号与 commit
- 诚实说明覆盖局限
- 始终生成输出文件

**不要：**

- 跳过 git 历史分析
- 无证据的泛化发现
- 时间受限却宣称全量分析
- 漏查测试覆盖
- 漏掉高爆炸半径变更
- 报告只输出到聊天（必须落盘文件）

---

## 支撑文档

- **[references/methodology.md](references/methodology.md)** - 逐步工作流（Phase 0-4）
- **[references/adversarial.md](references/adversarial.md)** - 攻击者建模与利用场景（Phase 5）
- **[references/reporting.md](references/reporting.md)** - 报告结构与格式（Phase 6）
- **[references/patterns.md](references/patterns.md)** - 常见漏洞模式速查（Java/Web）

---

**首次使用：** 从 [references/methodology.md](references/methodology.md) 开始，理解完整工作流。

**熟练用户：** 用本页决策树直接跳到所需内容。
