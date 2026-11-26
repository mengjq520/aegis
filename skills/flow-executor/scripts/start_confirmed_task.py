#!/usr/bin/env python3
"""Confirm a task, then start it only when the platform status is still 待启动.

Order: get_task_info -> get_task_list -> start_task only for status 0
-> get_task_list again. Stdout is one JSON object. Secrets are never printed.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

EXIT_OK = 0
EXIT_INPUT = 2
EXIT_ADAPTER = 3
EXIT_TASK = 4
EXIT_START = 5

STARTED_CODES = {"1", "4"}
PRODUCT_RE = re.compile(r"CP-[A-Za-z0-9]+-\d+(?:\.\d+)*")
DEVPRODUCTS_LINE_RE = re.compile(
    r"^\s*[-*]?\s*`?devProducts`?\s*[：:]\s*(.+)$",
    re.IGNORECASE | re.MULTILINE,
)
TASK_KEYS = (
    "task_number",
    "taskNumber",
    "task_num",
    "taskNum",
    "task_nums",
    "taskNums",
    "modifyNum",
)


class StartError(RuntimeError):
    """Stop the caller. code is the process exit code."""

    def __init__(self, code: int, error_code: str, message: str, record: dict[str, Any] | None = None):
        super().__init__(message)
        self.code = code
        self.error_code = error_code
        self.record = record


def first(obj: dict[str, Any], *keys: str) -> str:
    """Return the first non-empty scalar field."""
    for key in keys:
        value = obj.get(key)
        if value is None or isinstance(value, (list, dict)):
            continue
        text = str(value).strip()
        if text and text.lower() != "null":
            return text
    return ""


def split_ids(value: Any, found: list[str]) -> None:
    """Append task or product ids from a scalar or list."""
    if isinstance(value, str):
        for part in re.split(r"[,，;\s]+", value.strip()):
            if part and part not in found:
                found.append(part)
    elif isinstance(value, list):
        for item in value:
            split_ids(item, found)


def task_numbers(node: Any) -> list[str]:
    """Collect task numbers nested in a platform payload."""
    found: list[str] = []
    if isinstance(node, dict):
        for key in TASK_KEYS:
            if key in node:
                split_ids(node.get(key), found)
        for value in node.values():
            if isinstance(value, (dict, list)):
                for item in task_numbers(value):
                    if item not in found:
                        found.append(item)
    elif isinstance(node, list):
        for item in node:
            for number in task_numbers(item):
                if number not in found:
                    found.append(number)
    return found


def rows_of(payload: Any) -> list[dict[str, Any]]:
    """Normalize get_task_info and get_task_list payloads to row dicts."""
    data = payload.get("data") if isinstance(payload, dict) else None
    if isinstance(data, dict) and isinstance(data.get("items"), list):
        rows = data["items"]
    elif isinstance(data, list):
        rows = data
    else:
        rows = []
    return [row for row in rows if isinstance(row, dict)]


def matching_row(rows: list[dict[str, Any]], task_no: str) -> dict[str, Any] | None:
    """Return the single row for task_no. Multiple matches are an error."""
    matches = [row for row in rows if task_no in task_numbers(row)]
    if len(matches) > 1:
        raise StartError(EXIT_TASK, "BLOCKED_TASK", "任务编号匹配到多条平台记录")
    if len(matches) == 1:
        return matches[0]
    if len(rows) == 1 and not task_numbers(rows[0]):
        return rows[0]
    return None


def status_of(row: dict[str, Any]) -> tuple[str, str]:
    """Read the platform status code and display name."""
    code = first(row, "modifyStatus", "modify_status", "task_status", "status", "statusCode")
    name = first(row, "modifyStatusName", "modify_status_name", "task_status_name", "statusName", "statusDesc")
    return code, name


def read_products(root: Path) -> list[str]:
    """Read devProducts from the project local notes. Order is preserved."""
    products: list[str] = []
    seen: set[str] = set()
    for path in (root / "CLAUDE.local.md", root / ".claude" / "CLAUDE.local.md"):
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8-sig")
        except OSError:
            continue
        for match in DEVPRODUCTS_LINE_RE.finditer(text):
            for product in PRODUCT_RE.findall(match.group(1)):
                if product not in seen:
                    seen.add(product)
                    products.append(product)
        if products:
            return products
    return products


def call_mcp(tool: str, arguments: dict[str, Any], timeout: float) -> Any:
    """Call one dev-cli MCP tool and return its business JSON. Never prints secrets."""
    try:
        proc = subprocess.run(
            ["dev-cli", "mcp", tool, "--param", json.dumps(arguments, ensure_ascii=False)],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise StartError(EXIT_ADAPTER, "BLOCKED_TASK_ADAPTER", f"dev-cli mcp 不可用: {tool}") from exc
    if proc.returncode != 0 or not proc.stdout.strip():
        raise StartError(EXIT_ADAPTER, "BLOCKED_TASK_ADAPTER", f"dev-cli mcp {tool} 失败")
    try:
        outer = json.loads(proc.stdout)
        text = outer["data"]["content"][0]["text"]
        business = json.loads(text)
    except (KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
        raise StartError(EXIT_ADAPTER, "BLOCKED_TASK_ADAPTER", f"{tool} 返回无法解析") from exc
    if not isinstance(business, dict) or str(business.get("code")) != "200":
        raise StartError(EXIT_ADAPTER, "BLOCKED_TASK_ADAPTER", f"{tool} 业务返回失败")
    return business


def find_info(task_no: str, timeout: float) -> dict[str, Any]:
    """Load the task and require the returned number to match task_no."""
    payload = call_mcp("get_task_info", {"task_number": task_no}, timeout)
    row = matching_row(rows_of(payload), task_no)
    if row is None:
        raise StartError(EXIT_TASK, "BLOCKED_TASK", "get_task_info 未返回该任务")
    numbers = task_numbers(row)
    if numbers and task_no not in numbers:
        raise StartError(EXIT_TASK, "BLOCKED_TASK", "get_task_info 返回的任务编号与 task_no 不一致")
    return row


def find_list_row(task_no: str, products: list[str], timeout: float) -> tuple[dict[str, Any], str]:
    """Query get_task_list until one product returns this task. Status comes from the list."""
    if not products:
        raise StartError(EXIT_INPUT, "BLOCKED_INPUT", "缺少产品线：任务详情无 product_no，且未配置 devProducts")
    tried: list[str] = []
    for product in products:
        tried.append(product)
        payload = call_mcp(
            "get_task_list",
            {"tproduct_id": product, "task_nums": task_no, "page_num": 1, "page_size": 5},
            timeout,
        )
        row = matching_row(rows_of(payload), task_no)
        if row is not None:
            return row, product
    raise StartError(EXIT_TASK, "BLOCKED_TASK", "任务不存在或产品线未命中: " + ",".join(tried))


def product_candidates(info: dict[str, Any], given: str, root: Path) -> list[str]:
    """Prefer the task's own product, then an explicit argument, then local devProducts."""
    products: list[str] = []
    info_product = first(info, "product_no", "productNo", "productId", "tproduct_id")
    if given and info_product and given != info_product:
        raise StartError(EXIT_TASK, "BLOCKED_TASK", "传入产品线与任务详情不一致")
    for product in (given, info_product):
        if product and product not in products:
            products.append(product)
    for product in read_products(root):
        if product not in products:
            products.append(product)
    return products


def build_record(
    task_no: str,
    *,
    product_no: str = "",
    before_status: str = "",
    before_status_name: str = "",
    after_status: str = "",
    after_status_name: str = "",
    start_action: str = "NOT_AVAILABLE",
    verified: bool = False,
    error_code: str | None = None,
    error_message: str | None = None,
) -> dict[str, Any]:
    """Build the single JSON result. Status names are platform text, not a second source of truth."""
    record: dict[str, Any] = {
        "task_no": task_no,
        "product_no": product_no,
        "before_status": before_status,
        "before_status_name": before_status_name,
        "start_action": start_action,
        "after_status": after_status,
        "after_status_name": after_status_name,
        "verified": verified,
    }
    if error_code:
        record["error_code"] = error_code
        record["error_message"] = error_message or ""
    return record


def run(task_no: str, project_dir: Path, product_no: str, timeout: float) -> dict[str, Any]:
    """Start the task only when the list status is 0, then require a readback of 1 or 4."""
    info = find_info(task_no, timeout)
    products = product_candidates(info, product_no, project_dir)
    row, product = find_list_row(task_no, products, timeout)
    before_code, before_name = status_of(row)
    if not before_code:
        raise StartError(EXIT_TASK, "BLOCKED_TASK", "get_task_list 未返回任务状态")
    if before_code != "0":
        return build_record(
            task_no,
            product_no=product,
            before_status=before_code,
            before_status_name=before_name,
            after_status=before_code,
            after_status_name=before_name,
            start_action="SKIPPED_NOT_PENDING",
            verified=True,
        )
    start_error = ""
    try:
        call_mcp("start_task", {"task_nums": task_no}, timeout)
    except StartError as exc:
        start_error = str(exc)
    after_row, _ = find_list_row(task_no, [product], timeout)
    after_code, after_name = status_of(after_row)
    if after_code not in STARTED_CODES:
        message = "启动后回读状态不是进行中或开发中"
        if start_error:
            message = f"{message}；启动调用失败"
        record = build_record(
            task_no,
            product_no=product,
            before_status=before_code,
            before_status_name=before_name,
            after_status=after_code,
            after_status_name=after_name,
            start_action="FAILED",
            verified=False,
            error_code="BLOCKED_TASK_START",
            error_message=message,
        )
        raise StartError(EXIT_START, "BLOCKED_TASK_START", message, record=record)
    return build_record(
        task_no,
        product_no=product,
        before_status=before_code,
        before_status_name=before_name,
        after_status=after_code,
        after_status_name=after_name,
        start_action="EXECUTED",
        verified=True,
    )


def parse_args(argv: list[str]) -> argparse.Namespace:
    """Parse the task number and the project used only to find devProducts."""
    parser = argparse.ArgumentParser(description="待启动任务在确认后调用 start_task，并回读状态")
    parser.add_argument("--task-no", required=True)
    parser.add_argument("--project-dir", default=".")
    parser.add_argument("--product-no", default="")
    parser.add_argument("--timeout", type=float, default=30.0)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Print one JSON object and return 0 only when the task is confirmed in progress or skipped."""
    args = parse_args(sys.argv[1:] if argv is None else argv)
    task_no = args.task_no.strip()
    if not task_no:
        print(json.dumps({"error_code": "BLOCKED_INPUT", "error_message": "缺少 task_no"}, ensure_ascii=False))
        return EXIT_INPUT
    try:
        record = run(task_no, Path(args.project_dir).resolve(), args.product_no.strip(), args.timeout)
    except StartError as exc:
        record = exc.record or build_record(
            task_no,
            start_action="FAILED",
            verified=False,
            error_code=exc.error_code,
            error_message=str(exc),
        )
        print(json.dumps(record, ensure_ascii=False))
        print(str(exc), file=sys.stderr)
        return exc.code
    print(json.dumps(record, ensure_ascii=False))
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
