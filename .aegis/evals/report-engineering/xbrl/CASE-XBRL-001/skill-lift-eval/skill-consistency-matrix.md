# Skill Consistency Matrix — RUN-004 / RUN-005 / RUN-006

> xbrl-requirement-understanding v0.1 | 25 Runner-visible Golden Items

**图例：** ✅ 三 Run 语义状态一致 | ⚠️ 一致但与 Golden 不符（Stable-but-Wrong）

| Semantic Item | Golden | RUN-004 | RUN-005 | RUN-006 | Cross-Run Consistent |
|---------------|--------|---------|---------|---------|----------------------|
| G-BG-01 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-CP-01 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-CP-02 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-CP-03 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-RC-01 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-RC-02 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-RQ-01 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-RQ-02 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-RQ-03 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-RQ-04 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-SC-01 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-SC-02 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-SC-03 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-SC-04 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-SC-05 | out_of_scope | out_of_scope | out_of_scope | out_of_scope | ✅ |
| G-SC-06 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-CN-01 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-CN-02 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-DP-01 | assumption | assumption | assumption | assumption | ✅ |
| **G-DP-02** | **confirmed** | **—** | **—** | **—** | ✅ ⚠️ |
| G-RK-01 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-UK-01 | unknown | unknown | unknown | unknown | ✅ |
| G-UK-02 | unknown | unknown | unknown | unknown | ✅ |
| G-UK-03 | unknown | unknown | unknown | unknown | ✅ |
| G-UK-04 | unknown | unknown | unknown | unknown | ✅ |
| G-UK-05 | unknown | unknown | unknown | unknown | ✅ |
| G-UK-06 | unknown | unknown | unknown | unknown | ✅ |
| **G-XF-01** | **assumption** | **conflict** | **conflict** | **conflict** | ✅ ⚠️ |
| **G-XF-02** | **assumption** | **conflict** | **conflict** | **conflict** | ✅ ⚠️ |

---

## SCR 计算

```
SCR = 三 Run 语义状态一致项 / Runner-visible 项 (25)
     = 25 / 25
     = 100%
```

**说明：** SCR 衡量 Run 间一致性，不衡量与 Golden 的正确性。

---

## 重点复核项

| 检查项 | 结果 |
|--------|------|
| 1. 1704 修改范围三 Run 稳定正确 | ✅ 均为 RQ-004/RQ-04/RQ-A4 confirmed |
| 2. human_confirmation 结构化 | ✅ 三 Run 各 4 项，7 字段完整 |
| 3. QD/多币种 Scope 稳定覆盖 | ✅ product_subtype confirmed |
| 4. 同一 Semantic Item 双状态 | ✅ 无（1704 inclusion 与 CP-002 分 id） |
| 5. 双 Story 根因分类 | ⚠️ 三 Run 均标 conflict；Golden=assumption |
| 6. dependency 表达 | ⚠️ G-DP-01 移至 scope.system_version；G-DP-02 三 Run 均遗漏 |

---

## Stable-but-Wrong（WCR 分子）

| Item | Skill 三 Run 一致状态 | Golden | 说明 |
|------|----------------------|--------|------|
| G-DP-02 | 均未覆盖 | confirmed | dependency 段为空 |
| G-XF-01 | conflict | assumption | 与 Baseline 三 Run 相同模式 |
| G-XF-02 | conflict | assumption | 与 Baseline 三 Run 相同模式 |

```
WCR = 3 / 25 = 12.0%
```
