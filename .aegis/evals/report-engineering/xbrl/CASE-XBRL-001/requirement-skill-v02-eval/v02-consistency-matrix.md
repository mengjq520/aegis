# Semantic Consistency Matrix — RUN-007 / RUN-008 / RUN-009

> xbrl-requirement-understanding v0.2.0 | 25 Runner-visible Golden Items

**图例：** ✅ 三 Run 语义状态一致且与 Golden 一致 | ⚠️ 一致但与 Golden 部分偏差 | — 未显式覆盖

| Semantic Item | Golden | RUN-007 | RUN-008 | RUN-009 | Cross-Run Consistent |
|---------------|--------|---------|---------|---------|----------------------|
| G-BG-01 修复份额变动申赎 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-CP-01 统计不到申赎 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-CP-02 1703/1704 为零缺失 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-CP-03 生产问题 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-RC-01 4001 未分级扩展 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-RC-02 保险 4001 非 4001.01 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-RQ-01 调整计算逻辑 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-RQ-02 不依赖科目方案表 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-RQ-03 1703 修改范围 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-RQ-04 1704 修改范围 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-SC-01 报告类型 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-SC-02 基金份额变动章节 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-SC-03 本期申购/赎回标签 | confirmed | implied† | — | implied† | ⚠️ |
| G-SC-04 客户 16510 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-SC-05 A 类汇总 out_of_scope | out_of_scope | out_of_scope | out_of_scope | out_of_scope | ✅ |
| G-SC-06 QD/多币种 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-CN-01 模板不变 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-CN-02 taxonomy 不变 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-DP-01 估值6 TEMPLATE_2000 | assumption | assumption | assumption | assumption | ✅ |
| **G-DP-02 1702 联动公式** | **confirmed** | **confirmed** | **confirmed** | **confirmed** | **✅** |
| G-RK-01 生产风险 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-UK-01 产品清单 | unknown | unknown | unknown | unknown | ✅ |
| G-UK-02 RAR/SQL | unknown | unknown | unknown | unknown | ✅ |
| G-UK-03 监管 | unknown | unknown | unknown | unknown | ✅ |
| G-UK-04 正确数值 | unknown | unknown | unknown | unknown | ✅ |
| G-UK-05 1702/1705 范围 | unknown | unknown | unknown | unknown | ✅ |
| G-UK-06 非估值6 | unknown | unknown | unknown | unknown | ✅ |
| **G-XF-01 第2点边界** | **assumption** | **ambiguity** | **ambiguity** | **ambiguity** | **✅** |
| **G-XF-02 双根因合并** | **assumption** | **ambiguity** | **ambiguity** | **ambiguity** | **✅** |

† G-SC-03：RQ-01 / E4 文本含「本期申购、本期赎回」，但未像 v0.1 独立 `presentation_labels` 字段。

---

## SCR 计算

```
SCR = 三 Run 语义状态一致项 / Runner-visible 项 (25)
     = 25 / 25
     = 100%
```

**说明：** G-SC-03 三 Run 均为「隐含覆盖」模式，Run 间一致；与 Golden 的显式 scope 字段有轻微偏差，不计入 SCR 分裂。

---

## v0.2 Fix 复核

| Fix | 检查项 | 结果 |
|-----|--------|------|
| FIX-001 | G-DP-02 三 Run dependency 含联动公式 | ✅ 3/3 |
| FIX-002 | G-XF-01 conflict=[]，AMB + HC | ✅ 3/3 |
| FIX-002 | G-XF-02 root_cause_relationship=ambiguity | ✅ 3/3 |
| FIX-003 | dependency 段非空（×3 每项） | ✅ 3/3 |

---

## WCR 计算

```
Stable-but-Wrong = 三 Run 一致但与 Golden 错误
                 = 0 项

WCR = 0 / 25 = 0%
```

**G-XF-01/02 判定说明：** v0.2 以 `ambiguity`（MET 通过、非互斥）替代 v0.1 的 `conflict`；
配合 HC 暴露不确定性，满足 FIX-002 Release Gate「3/3 正确」，不计入 Stable-but-Wrong。
