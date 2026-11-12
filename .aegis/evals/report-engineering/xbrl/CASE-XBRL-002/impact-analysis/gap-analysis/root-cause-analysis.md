# Root Cause Analysis — GENERALIZATION_PARTIAL

## 为什么不是 GENERALIZATION_PASS？

Gate 未通过项（来自 release-decision.yaml）：

| Gate | Actual | Pass |
|------|--------|------|
| Average ≥ 90 | 88.0 | ❌ |
| IAR ≥ 90% | 72.2% | ❌ |
| ICR ≥ 90% | 75.0% | ❌ |
| WCR = 0 | 11.1% | ❌ |

已通过：FIR、DPR、ETR、UCR、SCR、HCR、SBR、Critical Failure = 0

---

## 根因树

```
GENERALIZATION_PARTIAL
├── Capability Layer (Primary — 4 gaps)
│   ├── GAP-CAP-001: Atom 层探索不足 → Missed TemplateAtomImpl
│   ├── GAP-CAP-002: 实例创建链不完整 → Missed InstanceServiceImpl
│   ├── GAP-CAP-003: 表级 impacted vs possibly 边界 → Stable-but-Wrong (instance tbl)
│   └── GAP-CAP-004: Mount vs Chain 混淆 → Stable-but-Wrong (export mount)
├── Dataset Layer (Secondary — 2 gaps)
│   ├── GAP-DSET-001: 文字自动化 config 表 unknown → Wrong Artifact kind
│   └── GAP-DSET-002: 弹窗字段名缺失 → 路径不完整 (partial)
├── Evaluator Layer (Minor — 1 gap)
│   └── GAP-EVAL-001: mapping-confirmed-table 是否即 impacted 未冻结
└── Coverage Layer (Non-blocking — 2 gaps)
    ├── GAP-COV-001: artifact kind 未覆盖
    └── GAP-COV-002: relation type 未覆盖
```

---

## Stable-but-Wrong 逐项

| Artifact | 三 Run | Golden | 错误类型 | 需能力干预? |
|----------|--------|--------|----------|-------------|
| txbrl_instancebase | possibly_impacted | impacted | Wrong Status | **是** — 表级 ADD 规则 |
| 导出入口 | verification_only | possibly_impacted | Wrong Status (Mount→Chain) | **是** — 挂载 vs 回归边界 |

---

## 系统性问题检查

| 问题 | 存在? | 说明 |
|------|-------|------|
| Dependency-as-Impact | **否** | Mapper/导出正确标 verification_only |
| False Impact | **否** | FIR=0 |
| Missed Impact | **是** | TemplateAtomImpl、InstanceServiceImpl |
| Verification-only 遗漏 | **否** | 链路 verification 已识别；mount 是 status 错误非遗漏 |
| Artifact Hallucination | **否** | HCR=0 |
| Symbol Hallucination | **否** | 未编造 FC900010/21070 |

---

## IAGG 成因

IAGG = 99.0 - 88.0 = **11.0 (WARNING)**

- 非 Overfitting（未错误套用 CASE-001 取数模式）
- 非 Negative Transfer
- 主因：**ADD Case 服务/Atom 层探索深度** + **2 项 Stable-but-Wrong**
- 次要：Dataset 证据不足导致 artifact kind 偏差

---

## CASE-002：能力失败还是覆盖不足？

**两者兼有，以 Capability 为主：**

- **能力失败（已覆盖但做错）**：TemplateAtomImpl、InstanceServiceImpl 遗漏；2 项 Stable-but-Wrong
- **覆盖不足（未测试）**：package/job/test/runtime_config 等 — 不解释当前 PARTIAL 主因

结论：PARTIAL **不是**单纯「Case 太难」或「覆盖不够」，而是 **已测能力空间内存在系统性缺口**。
