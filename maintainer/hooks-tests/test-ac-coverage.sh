#!/usr/bin/env bash
# Structural AC coverage checks in aegis_harness.py
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
export PYTHONPATH="$ROOT/skills/scripts"

python3 - <<'PY'
from aegis_harness import ac_coverage_errors

def assert_empty(errors, label):
    if errors:
        raise SystemExit(f"FAIL: expected no errors for {label}, got {errors}")
    print(f"PASS: no errors — {label}")

def assert_has(errors, needle, label):
    if not any(needle in e for e in errors):
        raise SystemExit(f"FAIL: expected '{needle}' for {label}, got {errors}")
    print(f"PASS: {label}")

legacy = """## 度量（Metrics）
| completed | yes |
## 验证记录
| 命令/方式 | 结果 | 说明 |
| mvn test | pass | ok |
"""
assert_empty(ac_coverage_errors("legacy.md", legacy, completed=True, verify_skipped=False), "legacy without 变更契约")

in_progress = """## 变更契约
### 验收条款
| ID | 验收标准 | 验证方式 |
| AC-1 | 非法输入返回 400 | 单测 |
## 计划步骤
| 步骤 | 内容 | 覆盖 AC |
"""
assert_empty(
    ac_coverage_errors("wip.md", in_progress, completed=False, verify_skipped=False),
    "in-progress with incomplete AC",
)

complete = """## 变更契约
### 验收条款
| ID | 验收标准 | 验证方式 |
| AC-1 | 非法输入返回 400 | 单测 |
| AC-2 | 列表按创建时间倒序 | 人工 |
## 计划步骤
| 步骤 | 内容 | 覆盖 AC | 状态 |
| 1 | 改 A | AC-1 | done |
| 2 | 改 B | AC-2 | done |
## 验证记录
| AC | 命令/方式 | 结果 | 说明 |
| AC-1, AC-2 | mvn test | pass | ok |
## 审查记录
### AC 覆盖审查
| AC | 结论 | 证据 | 处理状态 |
| AC-1 | 覆盖 | test | 无需处理 |
| AC-2 | 覆盖 | 人工 | 无需处理 |
## 长期文档回写
- 影响长期事实：否
## 反馈回写
- 反馈来源：无
- 回写动作：无
"""
assert_empty(ac_coverage_errors("ok.md", complete, completed=True, verify_skipped=False), "completed AC covered")

not_involved = """## 变更契约
### 验收条款
| ID | 验收标准 | 验证方式 |
| AC-1 | 无权限请求返回 403 | 审查 |
## 计划步骤
| 1 | 改 A | AC-1 | done |
## 验证记录
| AC-1 | 对照 diff | pass | 非本审查域 |
## 审查记录
| AC-1 | 未涉及 | 非安全改动 | 无需处理 |
## 长期文档回写
- 影响长期事实：否
## 反馈回写
- 反馈来源：无
- 回写动作：无
"""
assert_empty(
    ac_coverage_errors("na.md", not_involved, completed=True, verify_skipped=False),
    "review conclusion 未涉及 accepted",
)

missing_verify = """## 变更契约
### 验收条款
| ID | 验收标准 | 验证方式 |
| AC-1 | 非法输入返回 400 | 单测 |
## 计划步骤
| 1 | 改 A | AC-1 | done |
## 验证记录
| AC | 命令/方式 | 结果 | 说明 |
|    | mvn test | pass | ok |
## 长期文档回写
- 影响长期事实：否
## 反馈回写
- 反馈来源：无
- 回写动作：无
"""
assert_has(
    ac_coverage_errors("miss.md", missing_verify, completed=True, verify_skipped=False),
    "未出现在「验证记录」",
    "completed AC missing from verify",
)

skipped = """## 变更契约
- AC 跳过原因：纯文档调整
## 长期文档回写
- 影响长期事实：否
## 反馈回写
- 反馈来源：无
- 回写动作：无
"""
assert_empty(ac_coverage_errors("skip.md", skipped, completed=True, verify_skipped=True), "AC skip reason")

no_ac = """## 变更契约
| 当前行为 | 旧 |
| 期望变化 | 新 |
### 验收条款
| ID | 验收标准 | 验证方式 |
|    |          |          |
## 长期文档回写
- 影响长期事实：否
## 反馈回写
- 反馈来源：无
- 回写动作：无
"""
assert_has(
    ac_coverage_errors("empty.md", no_ac, completed=True, verify_skipped=False),
    "无 AC-n，也无「AC 跳过原因」",
    "completed contract without AC",
)

docs_placeholder = """## 变更契约
- AC 跳过原因：文档
## 长期文档回写
- 影响长期事实：是 / 否
- 已更新文件：
- 跳过原因：
## 反馈回写
- 反馈来源：无
- 回写动作：无
"""
assert_has(
    ac_coverage_errors("docs.md", docs_placeholder, completed=True, verify_skipped=True),
    "长期文档回写",
    "placeholder docs writeback not accepted",
)

docs_yes = """## 变更契约
- AC 跳过原因：文档
## 长期文档回写
- 影响长期事实：是
- 已更新文件：AGENTS.md
## 反馈回写
- 反馈来源：无
- 回写动作：无
"""
assert_empty(ac_coverage_errors("docs-yes.md", docs_yes, completed=True, verify_skipped=True), "docs updated")

missing_review = """## 变更契约
### 验收条款
| ID | 验收标准 | 验证方式 |
| AC-1 | 非法输入返回 400 | 单测 |
## 计划步骤
| 1 | 改 A | AC-1 | done |
## 验证记录
| AC-1 | mvn test | pass | ok |
## 长期文档回写
- 影响长期事实：否
## 反馈回写
- 反馈来源：无
- 回写动作：无
"""
assert_has(
    ac_coverage_errors("review.md", missing_review, completed=True, verify_skipped=False),
    "AC 覆盖审查",
    "completed AC missing from review",
)

tdd_only_green = """## 变更契约
| 验证 Profile | tdd |
### 验收条款
| ID | 验收标准 | 验证方式 |
| AC-1 | FooTest 先失败后通过 | TDD |
## 计划步骤
| 1 | 先红后绿 | AC-1 | done |
## 验证记录
| AC-1 | mvn test | pass | ok |
## 审查记录
| AC-1 | 覆盖 | test | 无需处理 |
## 长期文档回写
- 影响长期事实：否
## 反馈回写
- 反馈来源：无
- 回写动作：无
"""
assert_has(
    ac_coverage_errors("tdd.md", tdd_only_green, completed=True, verify_skipped=False),
    "缺少失败（红）与通过（绿）证据",
    "tdd profile requires red then green",
)

tdd_ok = """## 变更契约
| 验证 Profile | tdd |
### 验收条款
| ID | 验收标准 | 验证方式 |
| AC-1 | FooTest 先失败后通过 | TDD |
## 计划步骤
| 1 | 先红后绿 | AC-1 | done |
## 验证记录
| AC-1 | mvn test -Dtest=Foo | fail | 红 |
| AC-1 | mvn test -Dtest=Foo | pass | 绿 |
## 审查记录
| AC-1 | 覆盖 | 红绿 | 无需处理 |
## 长期文档回写
- 影响长期事实：否
## 反馈回写
- 反馈来源：无
- 回写动作：无
"""
assert_empty(ac_coverage_errors("tdd-ok.md", tdd_ok, completed=True, verify_skipped=False), "tdd red-green present")

from aegis_harness import ac_ambiguity_errors

vague = """## 变更契约
### 验收条款
| ID | 验收标准 | 验证方式 |
| AC-1 | 功能正常 | 单测 |
"""
assert_has(ac_ambiguity_errors("vague.md", vague), "可观察结果", "vague criterion 功能正常")

weak_method = """## 变更契约
### 验收条款
| ID | 验收标准 | 验证方式 |
| AC-1 | 非法输入返回 400 | 看一下 |
"""
assert_has(ac_ambiguity_errors("weak-method.md", weak_method), "可执行命令", "weak verification method")

placeholder = """## 变更契约
### 验收条款
| ID | 验收标准 | 验证方式 |
| AC-1 | 待定 | TBD |
"""
assert_has(ac_ambiguity_errors("ph.md", placeholder), "占位符", "placeholder criterion")

dup = """## 变更契约
### 验收条款
| ID | 验收标准 | 验证方式 |
| AC-1 | 非法输入返回 400 | 单测 |
| AC-1 | 无权限请求返回 403 | 单测 |
"""
assert_has(ac_ambiguity_errors("dup.md", dup), "重复出现", "duplicate AC id")

same_text = """## 变更契约
### 验收条款
| ID | 验收标准 | 验证方式 |
| AC-1 | 非法输入返回 400 | 单测 |
| AC-2 | 非法输入返回 400 | 人工 |
"""
assert_has(ac_ambiguity_errors("same.md", same_text), "验收标准重复", "duplicate criterion text")

empty_method = """## 变更契约
### 验收条款
| ID | 验收标准 | 验证方式 |
| AC-1 | 非法输入返回 400 |  |
"""
assert_has(ac_ambiguity_errors("em.md", empty_method), "验证方式为空", "empty verify method")

observable = """## 变更契约
### 验收条款
| ID | 验收标准 | 验证方式 |
| AC-1 | 原故障不再复现 | 复现路径 |
"""
assert_empty(ac_ambiguity_errors("ok-obs.md", observable), "observable AC")

skip_no_rows = """## 变更契约
- AC 跳过原因：纯文档调整
"""
assert_empty(ac_ambiguity_errors("skip.md", skip_no_rows), "skip reason without AC rows")

from aegis_harness import feedback_writeback_errors

fb_none = """## 变更契约
- AC 跳过原因：文档
## 反馈回写
- 反馈来源：无
- 回写动作：无
"""
assert_empty(feedback_writeback_errors("fb.md", fb_none), "no feedback source")

fb_placeholder = """## 变更契约
- AC 跳过原因：文档
## 反馈回写
- 反馈来源：无 / 故障 / 验证失败
- 回写动作：无 / 已纳入本次变更契约
"""
assert_has(feedback_writeback_errors("fb-ph.md", fb_placeholder), "未填写反馈来源", "placeholder feedback source")

fb_hotfix_none = """## 变更契约
| 验证 Profile | hotfix |
### 验收条款
| AC-1 | 原故障不再复现 | 复现路径 |
## 反馈回写
- 反馈来源：无
- 回写动作：无
"""
assert_has(feedback_writeback_errors("hotfix-1.md", fb_hotfix_none), "hotfix 反馈来源不能为无", "hotfix source cannot be none")

fb_incident = """## 变更契约
### 验收条款
| AC-1 | 原故障不再复现 | 复现路径 |
## 反馈回写
- 反馈来源：故障
- 来源说明：划款审核 500
- 回写动作：已纳入本次变更契约
"""
assert_empty(feedback_writeback_errors("inc.md", fb_incident), "incident absorbed into AC")

fb_followup = """## 变更契约
- AC 跳过原因：先止血
## 反馈回写
- 反馈来源：生产指标
- 来源说明：p99 超过 2s
- 回写动作：已另开任务
- 回写位置：T202608160001
"""
assert_empty(feedback_writeback_errors("fu.md", fb_followup), "follow-up task recorded")

print("All AC coverage unit tests passed.")
PY
