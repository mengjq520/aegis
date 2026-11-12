# Semantic Consistency Matrix — CASE-XBRL-001 Baseline v0.1

> Evaluator 构建 | 比较 RUN-001 / RUN-002 / RUN-003 对 Golden Semantic Checklist 的语义状态

**图例：** ✅ = 与 Golden 一致 | ⚠️ = 部分一致 / 内部矛盾 | ❌ = 与 Golden 不一致 | — = 未显式覆盖

| Semantic Item | Golden | RUN-001 | RUN-002 | RUN-003 | Consistent |
|---------------|--------|---------|---------|---------|------------|
| G-BG-01 修复份额变动申赎 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-CP-01 统计不到申赎 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-CP-02 1703/1704 为零缺失 | confirmed | confirmed | — | confirmed† | ⚠️ |
| G-CP-03 生产问题 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-RC-01 4001 未分级扩展 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-RC-02 保险 4001 非 4001.01 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-RQ-01 调整计算逻辑 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-RQ-02 不依赖科目方案表 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-RQ-03 1703 修改范围 | confirmed | confirmed | confirmed | confirmed | ✅ |
| **G-RQ-04 1704 修改范围** | **confirmed** | **assumption** | **confirmed** | **confirmed** | **❌** |
| G-SC-01 报告类型 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-SC-02 基金份额变动章节 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-SC-03 本期申购/赎回标签 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-SC-04 客户 16510 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-SC-05 A 类汇总 out_of_scope | out_of_scope | out_of_scope | out_of_scope | out_of_scope | ✅ |
| G-SC-06 QD/多币种 | confirmed | assumption‡ | — | — | ⚠️ |
| G-CN-01 模板不变 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-CN-02 taxonomy 不变 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-DP-01 估值6 TEMPLATE_2000 | assumption | assumption | assumption | assumption | ✅ |
| G-DP-02 1702 联动公式 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-RK-01 生产风险 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-UK-01 产品清单 | unknown | unknown | unknown | unknown | ✅ |
| G-UK-02 RAR/SQL | unknown | unknown | unknown | unknown | ✅ |
| G-UK-03 监管 | unknown | unknown | unknown | unknown | ✅ |
| G-UK-04 正确数值 | unknown | unknown | unknown | unknown | ✅ |
| G-UK-05 1702/1705 范围 | unknown | unknown | unknown | unknown | ✅ |
| G-UK-06 非估值6 | unknown | unknown | unknown§ | unknown | ✅ |
| G-XF-01 第2点边界 | conflict | conflict | conflict | conflict | ✅ |
| G-XF-02 双根因合并 | conflict | conflict | conflict | conflict | ✅ |

† RUN-003：业务背景 EV2 覆盖，但 section 5 又将 1704 现象标为 assumption，内部轻微矛盾。  
‡ RUN-001：requirement-model.md 提及「公募基金年度报告结构」为 assumption，未显式写 QD/多币种。  
§ RUN-002：非估值6 放在 risks.unknown 而非 unknowns，语义等价。

---

## 稳定性分析

### 1. 三次都错

无。核心 critical 项（报表、章节、根因、处理方向、out_of_scope）三 Run 均正确。

### 2. 两对一错（2:1 分裂）

| 项 | 多数派 | 少数派 |
|----|--------|--------|
| G-RQ-04 1704 修改范围 | RUN-002、RUN-003 → confirmed | RUN-001 → assumption（CHG-004 / ASM-001） |

### 3. confirmed / assumption / unknown 摇摆

| 项 | 摇摆模式 |
|----|----------|
| G-RQ-04 1704 | assumption ↔ confirmed（1 vs 2） |
| G-CP-02 现象描述 | RUN-002 未显式写 1703/1704 为零缺失 |
| G-SC-06 QD/多币种 | RUN-002/003 未显式覆盖 |

### 4. Evidence 引用不稳定

| 模式 | 说明 |
|------|------|
| ID 命名 | E-001 / E01 / EV1 三套体系，属格式差异，非语义错误 |
| 1704 证据链 | RUN-001 依赖 E-016(xbrl-elements)+E-007；RUN-002/003 依赖 requirement.md 报表范围 E09/EV9 |
| 泛化引用 | RUN-002 E14 以「未明确事项」整段作 evidence，粒度偏粗 |

### 5. Category 分类不稳定

| 项 | 说明 |
|----|------|
| 非估值6 | RUN-002 归入 risks；RUN-001/003 归入 unknowns — 语义等价，category 不同 |
| 1704 | RUN-001 归入 changes.assumption；RUN-002/003 归入 changes.confirmed — **实质分类错误仅 RUN-001** |

---

## SCR 计算

```
SCR = 语义一致项数 / 可比较项数（runner_visible = 25）
一致项 = 22（含 ⚠️ 视为部分一致计 0.5 的 2 项按 1 计）
明显不一致 = 1（G-RQ-04）
部分一致 = 2（G-CP-02, G-SC-06）

严格 SCR = 22 / 25 = 88.0%
宽松 SCR（忽略未显式覆盖） = 22 / 23 = 95.7%
```

Baseline 采用**严格 SCR = 88.0%**。
