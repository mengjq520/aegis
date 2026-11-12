#!/usr/bin/env python3
"""Create a dev-hub task via create_task.

Stdout is one JSON object. Secrets stay in-process.
--dry-run prints the payload. --yes submits it.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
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

PRIORITIES = ("紧急", "高", "中", "低")
TASK_TYPES = {
    2: "开发",
    4: "配置",
    5: "研究",
    11: "验收",
    102: "概要设计",
    103: "详细设计",
    104: "需求分析",
    105: "UED设计",
    106: "架构设计",
}
DATETIME_FMT = "%Y-%m-%d %H:%M:%S"


def require_text(value: str, label: str) -> str:
    text = value.strip()
    if not text:
        raise WorkloadError(EXIT_USAGE, f"{label} is required")
    return text


def validate_priority(value: str) -> str:
    text = require_text(value, "priority")
    if text not in PRIORITIES:
        raise WorkloadError(EXIT_USAGE, "priority must be one of 紧急/高/中/低")
    return text


def validate_task_type(value: str) -> int:
    try:
        code = int(value.strip())
    except ValueError as exc:
        raise WorkloadError(EXIT_USAGE, "task-type must be an integer code, 2=开发") from exc
    if code not in TASK_TYPES:
        known = ", ".join(f"{item}={name}" for item, name in TASK_TYPES.items())
        raise WorkloadError(EXIT_USAGE, f"task-type {code} is not supported here ({known})")
    return code


def validate_clock(value: str, label: str) -> str:
    text = value.strip()
    if not text:
        return ""
    try:
        datetime.strptime(text, DATETIME_FMT)
    except ValueError as exc:
        raise WorkloadError(EXIT_USAGE, f"{label} must be yyyy-MM-dd HH:mm:ss") from exc
    return text


def validate_hours(value: str) -> float:
    text = value.strip()
    if not text:
        raise WorkloadError(EXIT_USAGE, "estimate-hours is empty")
    try:
        hours = float(text)
    except ValueError as exc:
        raise WorkloadError(EXIT_USAGE, "estimate-hours must be a number") from exc
    if hours < 0:
        raise WorkloadError(EXIT_USAGE, "estimate-hours must be >= 0")
    return hours


def build_arguments(args: argparse.Namespace) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "task_name": require_text(args.task_name, "task-name"),
        "product_no": require_text(args.product_no, "product-no"),
        "priority_name": validate_priority(args.priority),
        "task_type": validate_task_type(args.task_type),
        "assignee_id": require_text(args.assignee, "assignee"),
        "task_source": require_text(args.task_source, "task-source"),
        "project_no": require_text(args.project_no, "project-no"),
    }
    if payload["task_source"] not in ("需求", "研发缺陷", "综合事务"):
        raise WorkloadError(EXIT_USAGE, "task-source must be 需求、研发缺陷 or 综合事务")
    if payload["task_source"] == "需求" and not (args.story_num or "").strip():
        raise WorkloadError(EXIT_USAGE, "story-num is required when task source is 需求")
    optional_text = {
        "task_description": args.description,
        "story_num": args.story_num,
        "pre_task_number": args.pre_task,
        "version_no": args.version_no,
        "task_response_id": args.owner,
        "reviewer_id": args.reviewer,
    }
    for key, value in optional_text.items():
        text = (value or "").strip()
        if text:
            payload[key] = text
    if args.estimate_hours:
        payload["estimate_workload"] = validate_hours(args.estimate_hours)
    for label, raw, key in (
        ("estimate-start", args.estimate_start, "estimate_start_time"),
        ("estimate-finish", args.estimate_finish, "estimate_finish_time"),
    ):
        clock = validate_clock(raw or "", label)
        if clock:
            payload[key] = clock
    if args.review:
        if not payload.get("reviewer_id"):
            raise WorkloadError(EXIT_USAGE, "reviewer is required when --review is set")
        payload["review_mark"] = 1
    return payload


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create a dev-hub task")
    parser.add_argument("--task-name", required=True)
    parser.add_argument("--product-no", required=True)
    parser.add_argument("--priority", required=True, help="紧急/高/中/低")
    parser.add_argument("--task-type", required=True, help="数字码，开发=2")
    parser.add_argument("--assignee", required=True, help="处理人域账号")
    parser.add_argument("--description", default="")
    parser.add_argument("--story-num", default="", help="关联需求编号；来源为需求时必填")
    parser.add_argument("--task-source", default="需求", help="需求、研发缺陷、综合事务")
    parser.add_argument("--pre-task", default="", help="前置任务编号，设计任务完成后挂开发任务用")
    parser.add_argument("--version-no", default="")
    parser.add_argument("--project-no", required=True, help="项目编号，从父任务列表的 project_no 读取")
    parser.add_argument("--owner", default="", help="负责人域账号")
    parser.add_argument("--estimate-hours", default="")
    parser.add_argument("--estimate-start", default="", help="yyyy-MM-dd HH:mm:ss")
    parser.add_argument("--estimate-finish", default="", help="yyyy-MM-dd HH:mm:ss")
    parser.add_argument("--review", action="store_true", help="需要审核")
    parser.add_argument("--reviewer", default="", help="审核人域账号，--review 时必填")
    parser.add_argument("--project-dir", default="")
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--yes", action="store_true")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    root = Path(args.project_dir).expanduser().resolve() if args.project_dir else Path.cwd().resolve()
    try:
        arguments = build_arguments(args)
    except WorkloadError as exc:
        print(str(exc), file=sys.stderr)
        return exc.code

    if args.dry_run:
        preview = {"dry_run": True, "tool": "create_task", "arguments": arguments}
        sys.stdout.write(json.dumps(preview, ensure_ascii=False, indent=2) + "\n")
        return EXIT_OK
    if not args.yes:
        print("拒绝提交：先 --dry-run 核对，再加 --yes", file=sys.stderr)
        return EXIT_USAGE

    try:
        url, headers = load_mcp_settings(root)
        client = McpClient(url, headers, timeout=args.timeout)
        business = client.call_tool("create_task", arguments)
    except WorkloadError as exc:
        print(str(exc), file=sys.stderr)
        return exc.code

    code = business.get("code") if isinstance(business, dict) else None
    out = {
        "ok": str(code) == "200",
        "code": code,
        "message": business.get("message") if isinstance(business, dict) else None,
        "submitted": arguments,
        "platform": business,
    }
    sys.stdout.write(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
    if str(code) != "200":
        print(f"create_task rejected: code={code}", file=sys.stderr)
        return EXIT_REJECTED
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
