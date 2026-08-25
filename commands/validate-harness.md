---
description: 验收 Aegis Harness 资产和端到端开发闭环
---

1. 结构校验：`python3 skills/scripts/aegis_harness.py validate`（需要 JSON 时加 `--json`）。
2. 端到端冒烟（不得并行，任务 Hook 测试共享 `.aegis/runs/`）：
   - `bash -n hooks/*.sh`
   - `bash hooks/tests/test-pre-tool-bash-guard.sh`
   - `bash hooks/tests/test-pre-plan-write-guard.sh`
   - `bash hooks/tests/test-pre-commit-task.sh`
   - `bash hooks/tests/test-e2e-task-lifecycle.sh`
   - `bash hooks/tests/test-settings-matchers.sh`
   - `bash hooks/tests/test-ac-coverage.sh`
3. 向用户给出 PASS/FAIL、error_count、warning_count，以及每条 ERROR 的修复指向。
