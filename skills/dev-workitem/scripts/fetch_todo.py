#!/usr/bin/env python3
"""Fetch and render the current user's dev-hub todo plan in one process.

The credential stays in process memory. Stdout is reserved for the final Markdown plan.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import re
import ssl
import sys
import urllib.error
import urllib.request
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True  # 单次子进程运行，任何环境都不落 __pycache__/*.pyc

from render_todo_plan import (
    build_plan,
    extract_req_nums,
    first,
    task_status_ok,
    validate_business_payload,
)
from resolve_products import (
    parse_products_arg,
    project_dir,
    resolve,
    resolve_modifier,
)

EXIT_PRODUCT_UNCONFIGURED = 2
EXIT_ACCESS_KEY_MISSING = 3
EXIT_MCP_UNAVAILABLE = 4
EXIT_INVALID_RESPONSE = 5

PAGE_SIZE = 60
TASK_CAP_PER_PRODUCT = 200
STORY_CAP = 500
ENV_PATTERN = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}")


class FetchError(RuntimeError):
    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code


@dataclass
class PageResult:
    items: list[dict[str, Any]]
    total: int


@dataclass
class ProductTasks:
    product: str
    items: list[dict[str, Any]]
    truncated: bool


def parse_rpc_body(raw: bytes) -> dict[str, Any]:
    text = raw.decode("utf-8-sig", errors="replace").strip()
    if not text:
        raise FetchError(EXIT_INVALID_RESPONSE, "empty MCP response")
    candidates = [
        line[5:].strip()
        for line in text.splitlines()
        if line.startswith("data:") and line[5:].strip()
    ]
    encoded = candidates[-1] if candidates else text
    try:
        payload = json.loads(encoded)
    except json.JSONDecodeError as exc:
        raise FetchError(EXIT_INVALID_RESPONSE, "MCP returned invalid JSON") from exc
    if not isinstance(payload, dict):
        raise FetchError(EXIT_INVALID_RESPONSE, "MCP response is not an object")
    return payload


def expand_header(value: Any) -> str:
    text = str(value)
    for name in ENV_PATTERN.findall(text):
        replacement = os.environ.get(name)
        if replacement is None or not replacement.strip():
            raise FetchError(EXIT_ACCESS_KEY_MISSING, f"missing environment variable: {name}")
        text = text.replace(f"${{{name}}}", replacement.strip())
    return text


def load_mcp_settings(root: Path) -> tuple[str, dict[str, str], str]:
    candidates = [root / ".claude" / ".mcp.json", root / ".mcp.json"]
    config_path = next((path for path in candidates if path.is_file()), None)
    if config_path is None:
        raise FetchError(EXIT_MCP_UNAVAILABLE, "dev-hub MCP config not found")
    try:
        config = json.loads(config_path.read_text(encoding="utf-8-sig"))
        server = config["mcpServers"]["dev-hub"]
        url = str(server["url"]).strip()
    except (OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
        raise FetchError(EXIT_MCP_UNAVAILABLE, "invalid dev-hub MCP config") from exc
    if not url:
        raise FetchError(EXIT_MCP_UNAVAILABLE, "dev-hub MCP URL is empty")

    headers = {
        str(name): expand_header(value)
        for name, value in (server.get("headers") or {}).items()
    }
    credential = os.environ.get("HUNDSUN_DEVOPS_ACCESS_KEY", "").strip()
    if not credential:
        credential = next(
            (
                value
                for name, value in headers.items()
                if name.lower() == "devops_access_key" and value.strip()
            ),
            "",
        )
    if not credential:
        raise FetchError(EXIT_ACCESS_KEY_MISSING, "HUNDSUN_DEVOPS_ACCESS_KEY is missing")
    if not any(name.lower() == "devops_access_key" for name in headers):
        headers["devops_access_key"] = credential
    return url, headers, credential


class McpClient:
    def __init__(self, url: str, headers: dict[str, str], timeout: float = 30.0):
        self.url = url
        self.headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            **headers,
        }
        self.timeout = timeout
        ca_file = os.environ.get("SSL_CERT_FILE", "").strip()
        if not ca_file and sys.platform == "darwin" and Path("/etc/ssl/cert.pem").is_file():
            # Python.org builds do not always inherit the macOS curl CA bundle.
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
            with urllib.request.urlopen(
                request,
                timeout=self.timeout,
                context=self.ssl_context,
            ) as response:
                rpc = parse_rpc_body(response.read())
        except urllib.error.HTTPError as exc:
            raise FetchError(EXIT_MCP_UNAVAILABLE, f"dev-hub HTTP {exc.code}") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise FetchError(EXIT_MCP_UNAVAILABLE, f"dev-hub unavailable: {exc}") from exc

        if rpc.get("error"):
            message = str((rpc.get("error") or {}).get("message") or "RPC error")
            raise FetchError(EXIT_MCP_UNAVAILABLE, f"dev-hub RPC error: {message}")
        result = rpc.get("result")
        if not isinstance(result, dict):
            raise FetchError(EXIT_INVALID_RESPONSE, "MCP result is missing")
        if result.get("isError"):
            raise FetchError(EXIT_MCP_UNAVAILABLE, f"dev-hub tool failed: {name}")

        texts = [
            item.get("text")
            for item in result.get("content", [])
            if isinstance(item, dict) and isinstance(item.get("text"), str)
        ]
        if not texts:
            raise FetchError(EXIT_INVALID_RESPONSE, f"{name} returned no JSON content")
        try:
            business = json.loads(texts[0])
            validate_business_payload(business, name)
        except (json.JSONDecodeError, ValueError) as exc:
            raise FetchError(EXIT_INVALID_RESPONSE, str(exc)) from exc
        return business


def find_user_id(payload: Any) -> str | None:
    if isinstance(payload, dict):
        value = payload.get("user_id")
        if value is not None and str(value).strip():
            return str(value).strip()
        for child in payload.values():
            found = find_user_id(child)
            if found:
                return found
    elif isinstance(payload, list):
        for child in payload:
            found = find_user_id(child)
            if found:
                return found
    return None


def parse_page(payload: Any, tool: str) -> PageResult:
    if not isinstance(payload, dict) or not isinstance(payload.get("data"), dict):
        raise FetchError(EXIT_INVALID_RESPONSE, f"{tool}: data object is missing")
    data = payload["data"]
    items = data.get("items")
    if not isinstance(items, list) or any(not isinstance(item, dict) for item in items):
        raise FetchError(EXIT_INVALID_RESPONSE, f"{tool}: data.items is invalid")
    try:
        total = int(data.get("total", len(items)))
    except (TypeError, ValueError) as exc:
        raise FetchError(EXIT_INVALID_RESPONSE, f"{tool}: total is invalid") from exc
    return PageResult(items=items, total=max(total, 0))


def fetch_product_tasks(
    client: McpClient,
    product: str,
    modifier: str,
) -> ProductTasks:
    page_number = 1
    rows: list[dict[str, Any]] = []
    total = 0
    while len(rows) < TASK_CAP_PER_PRODUCT:
        payload = client.call_tool(
            "get_task_list",
            {
                "tproductId": product,
                "modifier": modifier,
                "modifyStatus": "0,1,4,8",
                "pageNum": page_number,
                "pageSize": PAGE_SIZE,
            },
        )
        page = parse_page(payload, "get_task_list")
        total = page.total
        for item in page.items:
            rows.append({**item, "_source_product": product})
            if len(rows) >= TASK_CAP_PER_PRODUCT:
                break
        if not page.items or len(rows) >= total or len(page.items) < PAGE_SIZE:
            break
        page_number += 1
    return ProductTasks(product, rows, total > len(rows))


def fetch_tasks(
    client: McpClient,
    products: list[str],
    modifier: str,
) -> tuple[list[dict[str, Any]], list[str], list[str]]:
    results: dict[str, ProductTasks] = {}
    workers = min(max(len(products), 1), 4)
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {
            executor.submit(fetch_product_tasks, client, product, modifier): product
            for product in products
        }
        for future in concurrent.futures.as_completed(futures):
            result = future.result()
            results[result.product] = result

    rows: list[dict[str, Any]] = []
    empty_products: list[str] = []
    warnings: list[str] = []
    for product in products:
        result = results[product]
        rows.extend(result.items)
        if not result.items:
            empty_products.append(product)
        if result.truncated:
            warnings.append(f"{product} 任务已截断至 {TASK_CAP_PER_PRODUCT} 项")
    return rows, empty_products, warnings


def story_identity(story: dict[str, Any]) -> str:
    return first(story, "req_num", "story_num", "storyNum", "reqNum")


def fetch_linked_stories(
    client: McpClient,
    products: list[str],
    req_nums: list[str],
) -> tuple[list[dict[str, Any]], list[str]]:
    if not req_nums:
        return [], []
    page_number = 1
    rows: list[dict[str, Any]] = []
    total = 0
    while len(rows) < STORY_CAP:
        payload = client.call_tool(
            "get_story_list",
            {
                "tproduct_id": ",".join(products),
                "req_num": ",".join(req_nums),
                "pageNum": page_number,
                "pageSize": PAGE_SIZE,
            },
        )
        page = parse_page(payload, "get_story_list")
        total = page.total
        rows.extend(page.items[: max(STORY_CAP - len(rows), 0)])
        if not page.items or len(rows) >= total or len(page.items) < PAGE_SIZE:
            break
        page_number += 1

    requested = set(req_nums)
    rows = [row for row in rows if story_identity(row) in requested]
    returned = {story_identity(row) for row in rows if story_identity(row)}
    warnings: list[str] = []
    missing = requested - returned
    if missing:
        warnings.append(f"{len(missing)} 个关联需求未返回详情")
    if total > STORY_CAP:
        warnings.append(f"关联需求已截断至 {STORY_CAP} 项")
    return rows, warnings


def parse_modifier(raw: str) -> str:
    value = raw.strip()
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9._-]*", value):
        raise FetchError(EXIT_INVALID_RESPONSE, "modifier format is invalid")
    return value


def configured_products(root: Path, explicit: str) -> list[str]:
    if explicit:
        try:
            return parse_products_arg(explicit)
        except SystemExit as exc:
            raise FetchError(EXIT_PRODUCT_UNCONFIGURED, str(exc)) from exc
    products, _ = resolve(root)
    if not products:
        raise FetchError(
            EXIT_PRODUCT_UNCONFIGURED,
            "PRODUCT_UNCONFIGURED: provide --products CP-xxx-n.n",
        )
    return products


def run(args: argparse.Namespace) -> str:
    root = Path(args.project_dir).resolve() if args.project_dir else project_dir()
    products = configured_products(root, args.products)
    url, headers, credential = load_mcp_settings(root)
    client = McpClient(url, headers, timeout=args.timeout)

    if args.modifier:
        modifier = parse_modifier(args.modifier)
    else:
        modifier, _ = resolve_modifier(root)
        if not modifier:
            modifier = find_user_id(
                client.call_tool(
                    "get_user_by_credential",
                    {"credential": credential},
                )
            )
        if not modifier:
            raise FetchError(EXIT_INVALID_RESPONSE, "USER_UNRESOLVED")

    raw_tasks, empty_products, warnings = fetch_tasks(client, products, modifier)
    active_tasks = [task for task in raw_tasks if task_status_ok(task)]
    req_nums = extract_req_nums(active_tasks)
    raw_stories, story_warnings = fetch_linked_stories(client, products, req_nums)
    warnings.extend(story_warnings)
    warnings.extend(f"{product} 无在办任务" for product in empty_products)
    return build_plan(
        raw_tasks,
        raw_stories,
        products,
        warnings=warnings,
        include_orphan_note=not args.no_orphan_note,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Fetch and render dev-hub todo plan")
    parser.add_argument("--project-dir", help="business repository root")
    parser.add_argument("--products", default="", help="product ids, comma separated")
    parser.add_argument("--modifier", default="", help="domain account override")
    parser.add_argument("--timeout", type=float, default=30.0, help="MCP timeout seconds")
    parser.add_argument("--no-orphan-note", action="store_true")
    args = parser.parse_args()
    try:
        plan = run(args)
    except FetchError as exc:
        print(str(exc), file=sys.stderr)
        return exc.code
    except Exception as exc:  # fail closed for unexpected renderer/client errors
        print(f"UNEXPECTED_ERROR: {exc}", file=sys.stderr)
        return EXIT_INVALID_RESPONSE
    sys.stdout.write(plan)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
