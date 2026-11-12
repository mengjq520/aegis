#!/usr/bin/env python3
"""Stage 1 checks the design task. Stage 2 starts it only when it is 待启动.

Order: get_task_info -> get_task_list -> start_task only for modifyStatus=0
-> get_task_list again. Stdout is one JSON object. The access key is never printed.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import ssl
import sys
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

EXIT_OK = 0
EXIT_INPUT = 2
EXIT_ADAPTER = 3
EXIT_TASK = 4
EXIT_START = 5

DESIGN_TYPES = {
    "ARCHITECTURE": "架构设计",
    "OVERVIEW": "概要设计",
    "DETAILED": "详细设计",
}
DESIGN_REFERENCE = {
    "ARCHITECTURE": "references/architecture.md",
    "OVERVIEW": "references/overview.md",
    "DETAILED": "references/detailed.md",
}
CONTINUE_CODES = {"1", "4"}
COMPLETED_CODES = {"2", "6", "12"}
STORY_KEYS = {
    "story_nums",
    "storyNums",
    "story_num",
    "storyNum",
    "req_nums",
    "reqNums",
    "req_num",
    "reqNum",
    "task_story_no",
}
TASK_KEYS = (
    "task_nums",
    "taskNums",
    "task_number",
    "taskNumber",
    "task_num",
    "taskNum",
    "modifyNum",
)
TYPE_KEYS = ("typeName", "type_name", "taskTypeName")
PRODUCT_RE = re.compile(r"CP-[A-Za-z0-9]+-\d+(?:\.\d+)*")
DEVPRODUCTS_LINE_RE = re.compile(
    r"^\s*[-*]?\s*`?devProducts`?\s*[：:]\s*(.+)$",
    re.IGNORECASE | re.MULTILINE,
)
ENV_PATTERN = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}")


class PreflightError(RuntimeError):
    def __init__(self, code: int, error_code: str, message: str, record: dict[str, Any] | None = None):
        super().__init__(message)
        self.code = code
        self.error_code = error_code
        self.record = record


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def normalized_status(code: str) -> str:
    if code == "0":
        return "NOT_STARTED"
    if code in CONTINUE_CODES:
        return "IN_PROGRESS"
    if code in COMPLETED_CODES:
        return "COMPLETED"
    if code == "3":
        return "CANCELLED"
    if not code:
        return "UNKNOWN"
    return "BLOCKED"


def start_decision(code: str) -> str:
    """Return START, SKIP, or BLOCK. Unknown codes are never treated as 待启动."""
    if code == "0":
        return "START"
    if code in CONTINUE_CODES:
        return "SKIP"
    return "BLOCK"


def first(obj: dict[str, Any], *keys: str) -> str:
    for key in keys:
        value = obj.get(key)
        if value is None or isinstance(value, (list, dict)):
            continue
        text = str(value).strip()
        if text and text.lower() != "null":
            return text
    return ""


def split_ids(value: Any, found: list[str]) -> None:
    if isinstance(value, str):
        for part in re.split(r"[,，;\s]+", value.strip()):
            if part and part not in found:
                found.append(part)
    elif isinstance(value, list):
        for item in value:
            split_ids(item, found)


def collect_fields(node: Any, keys: set[str], found: list[str]) -> None:
    if isinstance(node, dict):
        for key, value in node.items():
            if key in keys:
                split_ids(value, found)
            else:
                collect_fields(value, keys, found)
    elif isinstance(node, list):
        for item in node:
            collect_fields(item, keys, found)


def task_numbers(node: Any) -> list[str]:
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


def list_rows(payload: Any) -> list[dict[str, Any]]:
    data = payload.get("data") if isinstance(payload, dict) else None
    if isinstance(data, dict) and isinstance(data.get("items"), list):
        rows = data["items"]
    elif isinstance(data, list):
        rows = data
    else:
        rows = []
    return [row for row in rows if isinstance(row, dict)]


def matching_row(rows: list[dict[str, Any]], task_no: str) -> dict[str, Any] | None:
    matches = [row for row in rows if task_no in task_numbers(row)]
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        raise PreflightError(EXIT_TASK, "BLOCKED_TASK", "任务编号匹配到多条平台记录")
    if len(rows) == 1 and not task_numbers(rows[0]):
        return rows[0]
    return None


def parse_rpc_body(raw: bytes) -> dict[str, Any]:
    text = raw.decode("utf-8-sig", errors="replace").strip()
    if not text:
        raise PreflightError(EXIT_ADAPTER, "BLOCKED_TASK_ADAPTER", "empty MCP response")
    candidates = [
        line[5:].strip()
        for line in text.splitlines()
        if line.startswith("data:") and line[5:].strip()
    ]
    encoded = candidates[-1] if candidates else text
    try:
        payload = json.loads(encoded)
    except json.JSONDecodeError as exc:
        raise PreflightError(EXIT_ADAPTER, "BLOCKED_TASK_ADAPTER", "MCP returned invalid JSON") from exc
    if not isinstance(payload, dict):
        raise PreflightError(EXIT_ADAPTER, "BLOCKED_TASK_ADAPTER", "MCP response is not an object")
    return payload


def expand_header(value: Any) -> str:
    text = str(value)
    for name in ENV_PATTERN.findall(text):
        replacement = os.environ.get(name)
        if replacement is None or not replacement.strip():
            raise PreflightError(
                EXIT_ADAPTER,
                "BLOCKED_TASK_ADAPTER",
                f"missing environment variable: {name}",
            )
        text = text.replace(f"${{{name}}}", replacement.strip())
    return text


def load_mcp_settings(root: Path) -> tuple[str, dict[str, str]]:
    candidates = [root / ".claude" / ".mcp.json", root / ".mcp.json"]
    config_path = next((path for path in candidates if path.is_file()), None)
    if config_path is None:
        raise PreflightError(EXIT_ADAPTER, "BLOCKED_TASK_ADAPTER", "dev-hub MCP config not found")
    try:
        config = json.loads(config_path.read_text(encoding="utf-8-sig"))
        server = config["mcpServers"]["dev-hub"]
        url = str(server["url"]).strip()
    except (OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
        raise PreflightError(EXIT_ADAPTER, "BLOCKED_TASK_ADAPTER", "invalid dev-hub MCP config") from exc
    if not url:
        raise PreflightError(EXIT_ADAPTER, "BLOCKED_TASK_ADAPTER", "dev-hub MCP URL is empty")
    headers = {
        str(name): expand_header(value)
        for name, value in (server.get("headers") or {}).items()
    }
    return url, headers


def read_products(root: Path) -> list[str]:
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


class McpClient:
    def __init__(self, url: str, headers: dict[str, str], timeout: float):
        self.url = url
        self.headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            **headers,
        }
        self.timeout = timeout
        ca_file = os.environ.get("SSL_CERT_FILE", "").strip()
        if not ca_file and sys.platform == "darwin" and Path("/etc/ssl/cert.pem").is_file():
            ca_file = "/etc/ssl/cert.pem"
        self.ssl_context = ssl.create_default_context(cafile=ca_file or None)

    def call_tool(self, name: str, arguments: dict[str, Any]) -> Any:
        payload = {
            "jsonrpc": "2.0",
            "id": uuid.uuid4().hex,
            "method": "tools/call",
            "params": {"name": name, "arguments": arguments},
        }
        request = urllib.request.Request(
            self.url,
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers=self.headers,
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout, context=self.ssl_context) as response:
                rpc = parse_rpc_body(response.read())
        except urllib.error.HTTPError as exc:
            raise PreflightError(EXIT_ADAPTER, "BLOCKED_TASK_ADAPTER", f"dev-hub HTTP {exc.code}") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise PreflightError(EXIT_ADAPTER, "BLOCKED_TASK_ADAPTER", f"dev-hub unavailable: {exc}") from exc
        if rpc.get("error"):
            message = str((rpc.get("error") or {}).get("message") or "RPC error")
            raise PreflightError(EXIT_ADAPTER, "BLOCKED_TASK_ADAPTER", f"dev-hub RPC error: {message}")
        result = rpc.get("result")
        if not isinstance(result, dict):
            raise PreflightError(EXIT_ADAPTER, "BLOCKED_TASK_ADAPTER", "MCP result is missing")
        if result.get("isError"):
            raise PreflightError(EXIT_ADAPTER, "BLOCKED_TASK_ADAPTER", f"dev-hub tool failed: {name}")
        texts = [
            item.get("text")
            for item in result.get("content", [])
            if isinstance(item, dict) and isinstance(item.get("text"), str)
        ]
        if not texts:
            raise PreflightError(EXIT_ADAPTER, "BLOCKED_TASK_ADAPTER", f"{name} returned no JSON content")
        try:
            business = json.loads(texts[0])
        except json.JSONDecodeError as exc:
            raise PreflightError(EXIT_ADAPTER, "BLOCKED_TASK_ADAPTER", f"{name} returned invalid JSON") from exc
        if isinstance(business, dict) and "code" in business and str(business.get("code")) != "200":
            message = str(business.get("message") or "unknown business error")
            raise PreflightError(
                EXIT_ADAPTER,
                "BLOCKED_TASK_ADAPTER",
                f"{name}: code={business.get('code')}: {message}",
            )
        return business


def find_task(client: McpClient, task_no: str, products: list[str]) -> tuple[dict[str, Any], str]:
    tried: list[str] = []
    for product in products:
        tried.append(product)
        payload = client.call_tool(
            "get_task_list",
            {"tproduct_id": product, "task_nums": task_no, "page_num": 1, "page_size": 5},
        )
        row = matching_row(list_rows(payload), task_no)
        if row is not None:
            return row, product
    raise PreflightError(EXIT_TASK, "BLOCKED_TASK", "任务不存在或当前产品线未命中: " + ",".join(tried))


def status_of(row: dict[str, Any]) -> tuple[str, str]:
    code = first(row, "modifyStatus", "modify_status", "status", "statusCode")
    name = first(row, "modifyStatusName", "modify_status_name", "statusName", "statusDesc")
    return code, name


def resolve_requirement(info: Any, row: dict[str, Any], given: str) -> str:
    found: list[str] = []
    collect_fields(info, STORY_KEYS, found)
    collect_fields(row, STORY_KEYS, found)
    if given:
        if not found:
            raise PreflightError(EXIT_TASK, "BLOCKED_TASK", "平台未返回关联需求，无法核对 requirement_id")
        if given not in found:
            raise PreflightError(EXIT_TASK, "BLOCKED_TASK", "任务关联需求与 requirement_id 不一致")
        return given
    if len(found) == 1:
        return found[0]
    if not found:
        raise PreflightError(EXIT_TASK, "BLOCKED_TASK", "平台未返回关联需求")
    raise PreflightError(EXIT_INPUT, "BLOCKED_INPUT", "任务关联多个需求，需要传入 --requirement-id")


def task_title_from_info(info: Any) -> str:
    if isinstance(info, dict):
        title = first(info, "name", "taskName", "modifyName", "title", "task_name")
        if title:
            return title
        data = info.get("data")
        if isinstance(data, dict):
            title = first(data, "name", "taskName", "modifyName", "title", "task_name")
            if title:
                return title
    return ""


def resolve_design_type(row: dict[str, Any], given: str) -> tuple[str, str]:
    """任务类型只认列表 typeName，不认任务标题。"""
    type_name = first(row, *TYPE_KEYS)
    hits = [code for code, name in DESIGN_TYPES.items() if type_name == name]
    if len(hits) != 1:
        label = type_name or "缺失"
        raise PreflightError(EXIT_TASK, "BLOCKED_TASK", f"任务类型「{label}」不是架构设计、概要设计或详细设计")
    if given and given != hits[0]:
        raise PreflightError(
            EXIT_TASK,
            "BLOCKED_TASK",
            f"任务类型「{type_name}」与 design_type={given} 不一致",
        )
    return hits[0], type_name


def build_record(
    args: argparse.Namespace,
    *,
    before_code: str = "",
    before_name: str = "",
    after_code: str = "",
    after_name: str = "",
    start_action: str = "NOT_AVAILABLE",
    verified: bool = False,
    product_no: str = "",
    type_name: str = "",
    task_title: str = "",
    error_code: str | None = None,
    error_message: str | None = None,
) -> dict[str, Any]:
    return {
        "task_no": args.task_no,
        "requirement_id": args.requirement_id,
        "design_type": args.design_type or None,
        "reference": DESIGN_REFERENCE.get(args.design_type),
        "product_no": product_no or None,
        "type_name": type_name or None,
        "task_title": task_title or None,
        "before_raw_status": before_code or None,
        "before_status": normalized_status(before_code),
        "modify_status_name_before": before_name or None,
        "start_action": start_action,
        "after_raw_status": after_code or None,
        "after_status": normalized_status(after_code),
        "modify_status_name_after": after_name or None,
        "verified": verified,
        "error_code": error_code,
        "error_message": error_message,
        "recorded_at": now_iso(),
    }


def run(args: argparse.Namespace) -> dict[str, Any]:
    root = Path(args.project_dir).expanduser().resolve() if args.project_dir else Path.cwd().resolve()
    products = [args.product_no] if args.product_no else read_products(root)
    if not products:
        raise PreflightError(EXIT_INPUT, "BLOCKED_INPUT", "缺少产品线：传入 --product-no 或在 CLAUDE.local.md 配置 devProducts")
    url, headers = load_mcp_settings(root)
    client = McpClient(url, headers, timeout=args.timeout)

    info = client.call_tool("get_task_info", {"task_number": args.task_no})
    info_numbers = task_numbers(info)
    if info_numbers and args.task_no not in info_numbers:
        raise PreflightError(EXIT_TASK, "BLOCKED_TASK", "get_task_info 返回的任务编号与 task_no 不一致")

    row, product = find_task(client, args.task_no, products)
    args.requirement_id = resolve_requirement(info, row, args.requirement_id or "")
    args.design_type, type_name = resolve_design_type(row, args.design_type or "")
    task_title = task_title_from_info(info)
    if not task_title:
        task_title = first(row, "name", "taskName", "modifyName", "title", "task_name")
    before_code, before_name = status_of(row)
    if not before_code:
        raise PreflightError(EXIT_TASK, "BLOCKED_TASK", "get_task_list 未返回 modifyStatus")

    decision = start_decision(before_code)
    if decision == "BLOCK":
        label = before_name or before_code
        raise PreflightError(EXIT_TASK, "BLOCKED_TASK", f"任务状态 {label} 不允许启动或继续设计")
    if decision == "SKIP":
        return build_record(
            args,
            before_code=before_code,
            before_name=before_name,
            after_code=before_code,
            after_name=before_name,
            start_action="SKIPPED_ALREADY_IN_PROGRESS",
            verified=True,
            product_no=product,
            type_name=type_name,
            task_title=task_title,
        )

    start_error = ""
    try:
        client.call_tool("start_task", {"task_nums": args.task_no})
    except PreflightError as exc:
        start_error = str(exc)
    after_row, _ = find_task(client, args.task_no, [product])
    after_code, after_name = status_of(after_row)
    if after_code not in CONTINUE_CODES:
        message = "启动后回读状态不是进行中或开发中"
        if start_error:
            message = f"{message}；启动调用失败：{start_error}"
        record = build_record(
            args,
            before_code=before_code,
            before_name=before_name,
            after_code=after_code,
            after_name=after_name,
            start_action="FAILED",
            verified=False,
            product_no=product,
            type_name=type_name,
            task_title=task_title,
            error_code="BLOCKED_TASK_START",
            error_message=message,
        )
        raise PreflightError(EXIT_START, "BLOCKED_TASK_START", message, record=record)
    return build_record(
        args,
        before_code=before_code,
        before_name=before_name,
        after_code=after_code,
        after_name=after_name,
        start_action="EXECUTED",
        verified=True,
        product_no=product,
        type_name=type_name,
        task_title=task_title,
    )


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Check a design task, then start it when it is 待启动")
    parser.add_argument("--task-no", required=True)
    parser.add_argument("--requirement-id", default="")
    parser.add_argument("--design-type", default="", choices=["", *sorted(DESIGN_TYPES)])
    parser.add_argument("--product-no", default="")
    parser.add_argument("--project-dir", default="")
    parser.add_argument("--timeout", type=float, default=30.0)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        record = run(args)
    except PreflightError as exc:
        record = exc.record or build_record(
            args,
            start_action="FAILED" if exc.error_code == "BLOCKED_TASK_START" else "NOT_AVAILABLE",
            error_code=exc.error_code,
            error_message=str(exc),
        )
        sys.stdout.write(json.dumps(record, ensure_ascii=False) + "\n")
        print(f"{exc.error_code}: {exc}", file=sys.stderr)
        return exc.code
    except Exception as exc:
        record = build_record(
            args,
            error_code="BLOCKED_TASK_ADAPTER",
            error_message=f"UNEXPECTED_ERROR: {exc}",
        )
        sys.stdout.write(json.dumps(record, ensure_ascii=False) + "\n")
        print(f"BLOCKED_TASK_ADAPTER: {exc}", file=sys.stderr)
        return EXIT_ADAPTER
    sys.stdout.write(json.dumps(record, ensure_ascii=False) + "\n")
    return EXIT_OK if record["verified"] else EXIT_START


if __name__ == "__main__":
    raise SystemExit(main())
