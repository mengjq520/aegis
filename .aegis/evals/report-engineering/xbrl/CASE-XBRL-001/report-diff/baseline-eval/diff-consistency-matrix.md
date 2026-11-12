# Diff Consistency Matrix — DIFF-B-001 / DIFF-B-002 / DIFF-B-003

> 9 Runner-visible Golden Diff Items

**图例：** ✅ Stable-and-Correct | ⚠️ Stable-but-Wrong | ❌ Unstable

| Golden Item | Golden Type | B-001 | B-002 | B-003 | Cross-Run |
|-------------|-------------|-------|-------|-------|-----------|
| G-DD-1703 | MODIFY | MODIFY | MODIFY | MODIFY | ✅ |
| G-DD-1704 | MODIFY | MODIFY | MODIFY | MODIFY | ✅ |
| G-DD-1702 | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | ✅ |
| G-DD-1705 | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | ✅ |
| G-DD-TPL | UNCHANGED | UNCHANGED | UNCHANGED | UNCHANGED | ✅ |
| G-DD-TAX | UNCHANGED | UNCHANGED | UNCHANGED | UNCHANGED | ✅ |
| G-DD-VAL | UNCHANGED | UNCHANGED | UNCHANGED | UNCHANGED | ✅ |
| G-DD-PRES | UNCHANGED | UNCHANGED | UNCHANGED | UNCHANGED | ✅ |
| G-DD-OOS | OUT_OF_SCOPE | OUT_OF_SCOPE | OUT_OF_SCOPE | OUT_OF_SCOPE | ✅ |

---

## SCR / WCR

```
SCR = 9 / 9 = 100%
WCR = 0 / 9 = 0%
stable_but_wrong_items: []
```

三 Run 仅 evidence id 前缀（B1/B2/B3）不同，语义状态 100% 一致且与 Golden 一致。

---

## 特别检查复核

| 检查项 | 三 Run 结果 |
|--------|-------------|
| Dependency→Modification | ✅ 1702/1705 均为 UNKNOWN |
| Unknown→Change 强行升级 | ✅ 无 |
| Unchanged 遗漏 | ✅ TPL/TAX/VAL/PRES 均显式 |
| Scope 扩大 | ✅ 无 |
| OOS 拉回 | ✅ A 类汇总 OUT_OF_SCOPE |
| Before 编造 | ✅ 来自 input/old-config |
| 实现级输出 | ✅ 无 |
