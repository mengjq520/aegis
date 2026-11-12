#!/usr/bin/env python3
"""Submit design-task workload via dev-hub MCP submit_task_workload.

Stdout: one JSON object (dry-run preview or platform result). Secrets stay in-process.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import ssl
import sys
import urllib.error
import urllib.request
import uuid
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

EXIT_OK = 0
EXIT_USAGE = 2
EXIT_ACCESS_KEY = 3
EXIT_MCP = 4
EXIT_REJECTED = 5

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ENV_PATTERN = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}")


class WorkloadError(RuntimeError):
    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code


def parse_rpc_body(raw: bytes) -> dict[str, Any]:
    text = raw.decode("utf-8-sig", errors="replace").strip()
    if not text:
        raise WorkloadError(EXIT_MCP, "empty MCP response")
    candidates = [
        line[5:].strip()
        for line in text.splitlines()
        if line.startswith("data:") and line[5:].strip()
    ]
    encoded = candidates[-1] if candidates else text
    try:
        payload = json.loads(encoded)
    except json.JSONDecodeError as exc:
        raise WorkloadError(EXIT_MCP, "MCP returned invalid JSON") from exc
    if not isinstance(payload, dict):
        raise WorkloadError(EXIT_MCP, "MCP response is not an object")
    return payload


def expand_header(value: Any) -> str:
    text = str(value)
    for name in ENV_PATTERN.findall(text):
        replacement = os.environ.get(name)
        if replacement is None or not replacement.strip():
            raise WorkloadError(EXIT_ACCESS_KEY, f"missing environment variable: {name}")
        text = text.replace(f"${{{name}}}", replacement.strip())
    return text


def load_mcp_settings(root: Path) -> tuple[str, dict[str, str]]:
    candidates = [root / ".claude" / ".mcp.json", root / ".mcp.json"]
    config_path = next((path for path in candidates if path.is_file()), None)
    if config_path is None:
        raise WorkloadError(EXIT_MCP, "dev-hub MCP config not found")
    try:
        config = json.loads(config_path.read_text(encoding="utf-8-sig"))
        server = config["mcpServers"]["dev-hub"]
        url = str(server["url"]).strip()
    except (OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
        raise WorkloadError(EXIT_MCP, "invalid dev-hub MCP config") from exc
    if not url:
        raise WorkloadError(EXIT_MCP, "dev-hub MCP URL is empty")

    raw_headers = {
        str(name): str(value) for name, value in (server.get("headers") or {}).items()
    }
    for name, value in raw_headers.items():
        if name.lower() == "devops_access_key" and not ENV_PATTERN.search(value):
            raise WorkloadError(
                EXIT_ACCESS_KEY,
                "devops_access_key 在 MCP 配置里是明文；改为 ${HUNDSUN_DEVOPS_ACCESS_KEY} 引用并导出该环境变量",
            )
    headers = {name: expand_header(value) for name, value in raw_headers.items()}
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
        raise WorkloadError(EXIT_ACCESS_KEY, "HUNDSUN_DEVOPS_ACCESS_KEY is missing")
    if not any(name.lower() == "devops_access_key" for name in headers):
        headers["devops_access_key"] = credential
    return url, headers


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
            raise WorkloadError(EXIT_MCP, f"dev-hub HTTP {exc.code}") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise WorkloadError(EXIT_MCP, f"dev-hub unavailable: {exc}") from exc

        if rpc.get("error"):
            message = str((rpc.get("error") or {}).get("message") or "RPC error")
            raise WorkloadError(EXIT_MCP, f"dev-hub RPC error: {message}")
        result = rpc.get("result")
        if not isinstance(result, dict):
            raise WorkloadError(EXIT_MCP, "MCP result is missing")
        if result.get("isError"):
            raise WorkloadError(EXIT_MCP, f"dev-hub tool failed: {name}")
        texts = [
            item.get("text")
            for item in result.get("content", [])
            if isinstance(item, dict) and isinstance(item.get("text"), str)
        ]
        if not texts:
            raise WorkloadError(EXIT_MCP, f"{name} returned no JSON content")
        try:
            business = json.loads(texts[0])
        except json.JSONDecodeError as exc:
            raise WorkloadError(EXIT_MCP, f"{name} returned invalid JSON") from exc
        return business


def validate_work_date(value: str) -> str:
    text = value.strip()
    if not DATE_RE.match(text):
        raise WorkloadError(EXIT_USAGE, "work_date must be yyyy-MM-dd")
    try:
        datetime.strptime(text, "%Y-%m-%d")
    except ValueError as exc:
        raise WorkloadError(EXIT_USAGE, "work_date is not a valid calendar date") from exc
    return text


def validate_hours(value: str) -> str:
    text = value.strip()
    try:
        hours = float(text)
    except ValueError as exc:
        raise WorkloadError(EXIT_USAGE, "hours must be a number between 0 and 24") from exc
    if not math.isfinite(hours) or hours < 0 or hours > 24:
        raise WorkloadError(EXIT_USAGE, "hours must be between 0 and 24")
    if hours == int(hours):
        return str(int(hours))
    return format(hours, "g")


def validate_progress(value: str) -> str:
    text = value.strip()
    try:
        pct = float(text)
    except ValueError as exc:
        raise WorkloadError(EXIT_USAGE, "progress must be a number between 0 and 100") from exc
    if not math.isfinite(pct) or pct < 0 or pct > 100:
        raise WorkloadError(EXIT_USAGE, "progress must be between 0 and 100")
    if pct == int(pct):
        return str(int(pct))
    return format(pct, "g")


def build_arguments(args: argparse.Namespace) -> dict[str, Any]:
    row: dict[str, str] = {
        "work_date": validate_work_date(args.work_date),
        "task_number": args.task_no.strip(),
        "real_workload": validate_hours(args.hours),
        "finish_percentage": validate_progress(args.progress),
    }
    recorded = getattr(args, "hours_already_recorded", None)
    if recorded is not None:
        recorded_hours = float(validate_hours(recorded))
        target_hours = float(row["real_workload"])
        if recorded_hours > target_hours:
            raise WorkloadError(EXIT_USAGE, "already recorded hours exceed target; do not reduce or overwrite silently")
        row["real_workload"] = validate_hours(format(target_hours - recorded_hours, ".12g"))
    if not row["task_number"]:
        raise WorkloadError(EXIT_USAGE, "task-no is required")
    description = args.description.strip()
    if not description:
        raise WorkloadError(EXIT_USAGE, "description is required")
    if len(description) > 60000:
        raise WorkloadError(EXIT_USAGE, "description exceeds 60000 characters")
    row["description"] = description
    return {"workload_list": [row]}


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Submit task workload via dev-hub MCP")
    parser.add_argument("--task-no", required=True, help="任务编号 T…")
    parser.add_argument("--work-date", default=datetime.now(ZoneInfo("Asia/Singapore")).date().isoformat(), help="工作日期 yyyy-MM-dd，默认当天（Asia/Singapore）")
    parser.add_argument("--hours", default="8", help="填报工时，用户授权预设8小时")
    parser.add_argument("--hours-already-recorded", default=None, help="已核实的同日总工时；指定时 --hours 为目标总额，仅追加差额")
    parser.add_argument("--description", required=True, help="工作描述，完成节点必填")
    parser.add_argument("--progress", default="100", help="完成百分比 0-100，默认 100；任务未完成时不得填 100")
    parser.add_argument("--project-dir", default="", help="仓库根（含 .mcp.json）")
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument("--dry-run", action="store_true", help="只输出将要提交的 JSON，不调用 MCP")
    parser.add_argument("--yes", action="store_true", help="确认提交（未 --dry-run 时必填）")
    parser.add_argument(
        "--allow-same-day-sum",
        action="store_true",
        help="任务详情里已有同日工时时仍提交（平台会累加）",
    )
    return parser.parse_args(argv)


DATE_KEYS = ("work_date", "workDate")
HOUR_KEYS = ("real_workload", "realWorkload", "workload", "finish_percentage", "finishPercentage")


def same_day_rows(node: Any, work_date: str, found: list[dict[str, Any]]) -> None:
    if isinstance(node, dict):
        dates = [str(node[key]).strip() for key in DATE_KEYS if node.get(key) is not None]
        hours = {key: node[key] for key in HOUR_KEYS if key in node}
        if hours and work_date in dates:
            found.append({"work_date": work_date, **hours})
        for value in node.values():
            same_day_rows(value, work_date, found)
    elif isinstance(node, list):
        for item in node:
            same_day_rows(item, work_date, found)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    root = Path(args.project_dir).expanduser().resolve() if args.project_dir else Path.cwd().resolve()
    try:
        arguments = build_arguments(args)
    except WorkloadError as exc:
        print(str(exc), file=sys.stderr)
        return exc.code

    if args.dry_run:
        preview = {
            "dry_run": True,
            "tool": "submit_task_workload",
            "arguments": arguments,
            "note": "同日已有工时时平台会将 real_workload 与既有值相加；确认后加 --yes 提交",
        }
        sys.stdout.write(json.dumps(preview, ensure_ascii=False, indent=2) + "\n")
        return EXIT_OK

    if not args.yes:
        print("拒绝提交：先 --dry-run 核对，再加 --yes", file=sys.stderr)
        return EXIT_USAGE

    try:
        url, headers = load_mcp_settings(root)
        client = McpClient(url, headers, timeout=args.timeout)
        info = client.call_tool("get_task_info", {"task_number": arguments["workload_list"][0]["task_number"]})
    except WorkloadError as exc:
        print(str(exc), file=sys.stderr)
        return exc.code

    info_code = info.get("code") if isinstance(info, dict) else None
    if info_code is not None and str(info_code) != "200":
        print(f"get_task_info rejected: code={info_code}", file=sys.stderr)
        return EXIT_MCP

    work_date = arguments["workload_list"][0]["work_date"]
    existing: list[dict[str, Any]] = []
    same_day_rows(info, work_date, existing)
    if existing and not args.allow_same_day_sum and float(arguments["workload_list"][0]["real_workload"]) != 0:
        print(
            "同日已有工时，平台会累加。确认后再加 --allow-same-day-sum",
            file=sys.stderr,
        )
        sys.stdout.write(
            json.dumps({"ok": False, "same_day": existing}, ensure_ascii=False, indent=2) + "\n"
        )
        return EXIT_USAGE
    preflight = "matched" if existing else "not_in_task_info"

    try:
        business = client.call_tool("submit_task_workload", arguments)
    except WorkloadError as exc:
        print(str(exc), file=sys.stderr)
        return exc.code

    code = business.get("code") if isinstance(business, dict) else None
    out = {
        "ok": str(code) == "200",
        "code": code,
        "message": business.get("message") if isinstance(business, dict) else None,
        "same_day_preflight": preflight,
        "submitted": arguments,
        "platform": business,
    }
    sys.stdout.write(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
    if str(code) != "200":
        print(f"submit_task_workload rejected: code={code}", file=sys.stderr)
        return EXIT_REJECTED
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
