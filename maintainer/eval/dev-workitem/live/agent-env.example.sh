#!/usr/bin/env bash
# Maintainer-only overrides for dev-workitem live eval.
# Copy to agent-env.local.sh beside this file; never commit secrets.

# export ANTHROPIC_AUTH_TOKEN='sk-...'
# export ANTHROPIC_BASE_URL='https://api.deepseek.com/anthropic'
# export CLAUDE_BIN="$(command -v claude)"
# export AEGIS_EVAL_KEYCHAIN_SERVICE='ClaudeCode.DeepSeek'
# export AEGIS_EVAL_KEYCHAIN_ACCOUNT="$USER"
# export AEGIS_EVAL_AGENT_MODEL='claude-code=deepseek-flash'
# export AEGIS_EVAL_HARNESS_BASE_URL='https://api.deepseek.com/anthropic'
# export AEGIS_EVAL_TIMEOUT='300'

# Tier: full (9 cases, release) | smoke (3 cases, daily)
# export AEGIS_EVAL_TIER='smoke'

# Budget guards (defaults from live/defaults.json, iteration-7 baseline + headroom)
# export AEGIS_EVAL_MAX_TOTAL_TOKENS_PER_CASE='80000'
# export AEGIS_EVAL_MAX_COST_PER_CASE='0.60'
# export AEGIS_EVAL_BUDGET_ACTION='fail'

# Override smoke case list (comma-separated eval ids)
# export AEGIS_EVAL_SMOKE_IDS='inbox-routing,plan-with-task-detail,negative-control-unrelated'
