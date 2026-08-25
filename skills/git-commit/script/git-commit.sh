#!/usr/bin/env bash
# Git 提交脚本（仅支持模板提交）
# 用法: sh script/git-commit.sh -f <模板文件> [--amend]

AMEND_FLAG=""
if [ "$1" = "--amend" ]; then
  AMEND_FLAG="--amend"
  shift
fi

if [ "$1" != "-f" ] || [ -z "$2" ]; then
  echo "错误: 必须使用模板文件提交"
  echo "用法: sh script/git-commit.sh [-f <模板文件>] [--amend]"
  exit 1
fi

if [ "$3" = "--amend" ]; then
  AMEND_FLAG="--amend"
fi

if [ ! -f "$2" ]; then
  echo "错误: 模板文件不存在: $2"
  exit 1
fi

git commit $AMEND_FLAG -F "$2"
