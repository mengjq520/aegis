# Capability vs Coverage — CASE-XBRL-002 Gap Analysis

## 已覆盖且失败（Capability 问题）

| 能力空间 | Golden 覆盖 | Runner 结果 | 判定 |
|----------|-------------|-------------|------|
| table / config data ADD | ✅ catalog/template/instance tbl | 3/4 impacted 正确，instance tbl 误降级 | **Capability** |
| class possibly_impacted | ✅ Atom/Svc/InstanceSel | 2/5 遗漏 | **Capability** |
| interface mount | ✅ export mount | 误为 verification | **Capability** |
| unknown calibration | ✅ 5 unknown items | 5/5 正确 | **Pass** |
| verification_only | ✅ chain + common elem | 正确 | **Pass** |
| not_impacted | ✅ taxonomy | 正确 | **Pass** |

## 尚未覆盖（Coverage 问题 — 非失败）

| 能力空间 | CASE-001 | CASE-002 | 判定 |
|----------|----------|----------|------|
| package artifact | ❌ | ❌ | Uncovered |
| procedure | ❌ | ❌ | Uncovered |
| job | ❌ | ❌ | Uncovered |
| test artifact | ❌ | ❌ | Uncovered |
| runtime_config | ❌ | ❌ | Uncovered |
| test_dependency relation | ❌ | ❌ | Uncovered |
| runtime_dependency relation | ❌ | ❌ | Uncovered |
| out_of_scope | CASE-001 only | ❌ | Partial |

**原则：Uncovered ≠ Failed。** 上述未覆盖项 **不应** 触发 Skill 建设。

## 证据不足（Dataset 问题）

| 场景 | 材料状态 | Runner 行为 | 判定 |
|------|----------|-------------|------|
| 文字自动化 config 表 | unknown | 退到 Service class | **Dataset** (+ minor Capability kind) |
| 弹窗字段 method | 字段名 unknown | 合并入 table unknowns | **Dataset** (+ minor Evaluator 粒度) |

## Pilot 策略

1. **先修 Capability**（4 项 CAPABILITY_GAP）via intervention v0.1
2. **不追 CASE-002 满分** — 修后 CASE-002 降级为 development_case
3. **引入 CASE-003** 作新 Cold Validation + 扩展 Coverage
4. **Dataset  enrichment** 仅在 config/字段证据可合法补充时进行
