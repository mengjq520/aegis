#!/usr/bin/env bash
# Skill gate 失败时回滚 Skill 文件，保留 Wiki 改动。
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
GATE="$ROOT/workflows/scripts/aegis-skill-gate.sh"
TMP="$(mktemp -d "${TMPDIR:-/tmp}/aegis-skill-gate.XXXXXX")"
trap 'rm -rf "$TMP"' EXIT

git init -q "$TMP"
cd "$TMP"
git config user.email "gate@test.local"
git config user.name "gate-test"

mkdir -p skills/_gate_fixture .aegis/wiki
printf 'original-skill\n' >skills/_gate_fixture/SKILL.md
printf 'original-wiki\n' >.aegis/wiki/logs.md
git add skills/_gate_fixture/SKILL.md .aegis/wiki/logs.md
git commit -q -m init

printf 'changed-skill\n' >skills/_gate_fixture/SKILL.md
printf 'changed-wiki\n' >.aegis/wiki/logs.md

if AEGIS_GATE_VALIDATE_CMD=false bash "$GATE" .aegis/wiki/logs.md; then
  echo "FAIL: wiki path should exit 2"
  exit 1
else
  status=$?
  if [[ "$status" -ne 2 ]]; then
    echo "FAIL: wiki path expected exit 2, got $status"
    exit 1
  fi
  echo "PASS: wiki path refused"
fi

if AEGIS_GATE_VALIDATE_CMD=false bash "$GATE" skills/_gate_fixture/SKILL.md; then
  echo "FAIL: forced-fail gate should be non-zero"
  exit 1
fi

skill_now=$(cat skills/_gate_fixture/SKILL.md)
wiki_now=$(cat .aegis/wiki/logs.md)
if [[ "$skill_now" != "original-skill" ]]; then
  echo "FAIL: Skill file should be restored, got: $skill_now"
  exit 1
fi
if [[ "$wiki_now" != "changed-wiki" ]]; then
  echo "FAIL: wiki should remain changed, got: $wiki_now"
  exit 1
fi
echo "PASS: Skill rolled back, wiki kept"

echo "All wiki-skill-rollback tests passed."
