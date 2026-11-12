#!/usr/bin/env python3
"""Finish a non-dev task via dev-hub finish_task.

The gate is: design_description is filled and matches the task title.
--dry-run reads the task and prints the payload. --yes submits it.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from submit_workload import (  # noqa: E402
    EXIT_MCP,
    EXIT_OK,
    EXIT_REJECTED,
    EXIT_USAGE,
    McpClient,
    WorkloadError,
    load_mcp_settings,
)

GENERIC = ("架构设计", "概要设计", "详细设计", "需求分析", "UED设计", "开发")
DESIGN_TYPES = {102: "概要设计", 103: "详细设计", 106: "架构设计"}


def require_text(value: str, label: str) -> str:
    text = value.strip()
    if not text:
        raise WorkloadError(EXIT_USAGE, f"{label} is required")
    return text


def topic_core(name: str) -> str:
    text = re.sub(r"[「」【】\[\]（）()\s:：]", "", name)
    for word in GENERIC:
        text = text.replace(word, "")
    return text


def design_matches(name: str, design: str) -> bool:
    core = topic_core(name)
    plain = re.sub(r"\s+", "", design)
    if len(core) < 4:
        return True
    return core in plain


def first_task(payload: Any, task_no: str) -> dict[str, Any]:
    rows = payload.get("data") if isinstance(payload, dict) else None
    if isinstance(rows, dict):
        rows = rows.get("items") or rows.get("list") or [rows]
    if not isinstance(rows, list) or not rows:
        raise WorkloadError(EXIT_MCP, f"task not found: {task_no}")
    row = rows[0]
    if not isinstance(row, dict):
        raise WorkloadError(EXIT_MCP, "task payload is not an object")
    return row


def validate_ready(row: dict[str, Any], task_no: str) -> str:
    name = str(row.get("name") or "").strip()
    design = str(row.get("design_description") or "").strip()
    task_type = row.get("task_type")
    type_name = str(row.get("task_type_name") or "")
    allowed_name = DESIGN_TYPES.get(task_type) if isinstance(task_type, int) else None
    if allowed_name is None and type_name not in DESIGN_TYPES.values():
        raise WorkloadError(EXIT_USAGE, "只完成详细设计、概要设计、架构设计，当前类型不改完成状态")
    if not design:
        raise WorkloadError(EXIT_USAGE, "设计方案未回填，不能完成任务")
    if not design_matches(name, design):
        raise WorkloadError(EXIT_USAGE, "设计方案与当前任务主题不一致")
    number = str(row.get("task_number") or task_no)
    if number and number != task_no:
        raise WorkloadError(EXIT_USAGE, "回读任务编号与 --task-no 不一致")
    return design


def build_arguments(args: argparse.Namespace, row: dict[str, Any]) -> dict[str, Any]:
    try:
        hours = float(str(args.hours).strip())
    except ValueError as exc:
        raise WorkloadError(EXIT_USAGE, "hours must be a number") from exc
    if hours <= 0 or hours > 24:
        raise WorkloadError(EXIT_USAGE, "hours must be greater than 0 and at most 24")
    product = (args.product_no or str(row.get("product_no") or "")).strip()
    if not product:
        raise WorkloadError(EXIT_USAGE, "product-no is missing on the task")
    payload: dict[str, Any] = {
        "tproduct_id": product,
        "task_nums": require_text(args.task_no, "task-no"),
        "real_workload": hours,
    }
    description = (args.description or "").strip()
    if description:
        payload["description"] = description
    return payload


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Finish a design task when its design text matches the title")
    parser.add_argument("--task-no", required=True)
    parser.add_argument("--hours", default="8", help="当日工时，默认8小时；数字，大于0且不超过24")
    parser.add_argument("--description", default="", help="当日工作描述，随工时写入")
    parser.add_argument("--product-no", default="", help="缺省用任务上的 product_no")
    parser.add_argument("--project-dir", default="")
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--yes", action="store_true")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    root = Path(args.project_dir).expanduser().resolve() if args.project_dir else Path.cwd().resolve()
    try:
        url, headers = load_mcp_settings(root)
        client = McpClient(url, headers, timeout=args.timeout)
        info = client.call_tool("get_task_info", {"task_number": args.task_no.strip()})
        row = first_task(info, args.task_no.strip())
        validate_ready(row, args.task_no.strip())
        arguments = build_arguments(args, row)
    except WorkloadError as exc:
        print(str(exc), file=sys.stderr)
        return exc.code

    preview = {
        "tool": "finish_task",
        "task_name": row.get("name"),
        "task_type_name": row.get("task_type_name"),
        "design_filled": True,
        "topic_match": True,
        "arguments": arguments,
        "note": "不传 suggestion，避免改写已回填的设计方案。产品开启设计-开发严格匹配时平台会返回 -1。",
    }
    if args.dry_run:
        preview["dry_run"] = True
        sys.stdout.write(json.dumps(preview, ensure_ascii=False, indent=2) + "\n")
        return EXIT_OK
    if not args.yes:
        print("拒绝提交：先 --dry-run 核对，再加 --yes", file=sys.stderr)
        return EXIT_USAGE

    try:
        business = client.call_tool("finish_task", arguments)
    except WorkloadError as exc:
        print(str(exc), file=sys.stderr)
        return exc.code

    code = business.get("code") if isinstance(business, dict) else None
    message = business.get("message") if isinstance(business, dict) else None
    strict_match = isinstance(message, str) and "设计开发严格匹配" in message
    out = {
        "ok": str(code) == "200",
        "code": code,
        "message": message,
        "reason": "strict_match" if strict_match else None,
        "submitted": arguments,
        "platform": business,
    }
    sys.stdout.write(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
    if str(code) != "200":
        print(f"finish_task rejected: code={code}", file=sys.stderr)
        return EXIT_REJECTED
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
