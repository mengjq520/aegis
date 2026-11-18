#!/usr/bin/env python3
"""Bind one created task to the AI workflow selected from its task type and title.

Reads `.dev-cli/workflow-bind-rules.json` when the project has it.
Otherwise uses the built-in map for 概要设计, 详细设计, 开发, and the
security flow for vulnerability-titled development tasks.
架构设计 is left unbound unless that file names it.
For development tasks, a rule's titleKeywords may override the type mapping:
a vulnerability fix titled 漏洞/安全 goes to the security flow.
The built-in security flow is used only when the product's template list
contains it; otherwise the task falls back to the normal development flow.
Stdout is one JSON object. Credentials are not printed.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

from fetch_todo import EXIT_INVALID_RESPONSE, EXIT_MCP_UNAVAILABLE, FetchError, McpClient, load_mcp_settings

EXIT_USAGE = 2
EXIT_UNMATCHED = 6

CODE_TO_NAME = {
    106: "架构设计",
    102: "概要设计",
    103: "详细设计",
    2: "开发",
}

BUILTIN_BY_NAME = {
    "概要设计": ("tpl-1793936397720", "Aegis · 【设计任务】概要/详细设计前置准备（4 步）"),
    "详细设计": ("tpl-1793936397720", "Aegis · 【设计任务】概要/详细设计前置准备（4 步）"),
    "开发": ("tpl-1793931909149", "Aegis · 【开发任务】AI 辅助编码全流程（5 步）"),
    "编码": ("tpl-1793931909149", "Aegis · 【开发任务】AI 辅助编码全流程（5 步）"),
    "程序开发": ("tpl-1793931909149", "Aegis · 【开发任务】AI 辅助编码全流程（5 步）"),
}

SECURITY_FLOW_CODE = "tpl-1794392598900"
SECURITY_FLOW_NAME = "Aegis ·【安全任务】安全问题修复与验证"
SECURITY_TITLE_KEYWORDS = ["漏洞", "安全修复", "安全漏洞", "CVE-", "CVE：", "脆弱性", "风险修复", "安全扫描"]


def emit(payload: dict[str, Any], code: int) -> int:
    print(json.dumps(payload, ensure_ascii=False))
    return code


DEVELOP_TYPE_NAMES = {"开发", "编码", "程序开发"}


def load_rules(project: Path) -> tuple[list[dict[str, Any]], str]:
    path = project / ".dev-cli" / "workflow-bind-rules.json"
    if not path.is_file():
        rows: list[dict[str, Any]] = [
            {
                "flow_code": SECURITY_FLOW_CODE,
                "flow_name": SECURITY_FLOW_NAME,
                "task_type_names": [],
                "title_keywords": SECURITY_TITLE_KEYWORDS,
            }
        ]
        for name, (code, label) in BUILTIN_BY_NAME.items():
            rows.append(
                {
                    "flow_code": code,
                    "flow_name": label,
                    "task_type_names": [name],
                    "title_keywords": [],
                }
            )
        return rows, "builtin"
    rules = json.loads(path.read_text(encoding="utf-8-sig"))
    templates = rules.get("templates") or {}
    rows: list[dict[str, Any]] = []
    for rule in rules.get("matchOrder") or []:
        template = templates.get(rule.get("bucket")) or {}
        flow_code = str(template.get("tplCode") or "").strip()
        if not flow_code:
            continue
        rows.append(
            {
                "flow_code": flow_code,
                "flow_name": str(template.get("name") or "").strip(),
                "task_type_names": [str(x).strip() for x in (rule.get("taskTypeNames") or []) if str(x).strip()],
                "title_keywords": [str(x).strip() for x in (rule.get("titleKeywords") or []) if str(x).strip()],
            }
        )
    return rows, str(path)


def resolve_type_name(task_type: int | None, task_type_name: str | None) -> str:
    name = (task_type_name or "").strip()
    if name:
        return name
    if task_type is None:
        return ""
    return CODE_TO_NAME.get(task_type, "")


def select_flow(
    type_name: str,
    task_name: str,
    rules: list[dict[str, Any]],
) -> dict[str, Any] | None:
    default = None
    for rule in rules:
        if type_name and type_name in rule["task_type_names"]:
            default = rule
            break
    title = (task_name or "").strip()
    if type_name in DEVELOP_TYPE_NAMES and title:
        low = title.lower()
        for rule in rules:
            if any(keyword.lower() in low for keyword in rule["title_keywords"]):
                return rule
    return default


def flow_available(client: McpClient, product_no: str) -> bool | None:
    """True/False when the product template list is readable, None when unknown."""
    try:
        result = client.call_tool("get_flow_template_list", {"product_no": product_no})
    except FetchError:
        return None
    templates = result.get("templates") if isinstance(result, dict) else None
    if not isinstance(templates, list):
        return None
    return any(
        str(item.get("tplCode") or "").strip() == SECURITY_FLOW_CODE
        for item in templates
        if isinstance(item, dict)
    )


def bind_failed(rows: Any) -> str | None:
    if not isinstance(rows, list) or not rows:
        return "bind_ai_flow returned no data"
    reasons = []
    for row in rows:
        if not isinstance(row, dict):
            return "bind_ai_flow data row is not an object"
        if str(row.get("flowCode") or "").strip():
            continue
        reasons.append(str(row.get("flowName") or row.get("bizNo") or "bind failed"))
    if reasons:
        return "; ".join(reasons)
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description="Bind a task to its AI workflow")
    parser.add_argument("--project-dir", required=True)
    parser.add_argument("--product-no", required=True)
    parser.add_argument("--task-no", required=True)
    parser.add_argument("--task-type", type=int)
    parser.add_argument("--task-type-name")
    parser.add_argument("--task-name", default="", help="任务名称；开发类任务据此识别安全/漏洞流程")
    args = parser.parse_args()

    project = Path(args.project_dir).expanduser().resolve()
    task_no = args.task_no.strip()
    product_no = args.product_no.strip()
    if not task_no or not product_no:
        return emit({"ok": False, "failure_code": "MISSING_INPUT", "message": "task-no and product-no are required"}, EXIT_USAGE)

    type_name = resolve_type_name(args.task_type, args.task_type_name)
    rules, source = load_rules(project)
    selected = select_flow(type_name, args.task_name, rules) if type_name else None
    if selected is None:
        return emit(
            {
                "ok": False,
                "failure_code": "FLOW_UNMATCHED",
                "task_no": task_no,
                "product_no": product_no,
                "task_type_name": type_name or None,
                "rules": source,
                "message": "没有与该任务类型对应的 AI 工作流，未绑定",
            },
            EXIT_UNMATCHED,
        )

    try:
        url, headers, _credential = load_mcp_settings(project)
        client = McpClient(url, headers)
    except FetchError as exc:
        return emit(
            {
                "ok": False,
                "failure_code": "MCP_UNAVAILABLE" if exc.code == EXIT_MCP_UNAVAILABLE else "BIND_FAILED",
                "task_no": task_no,
                "product_no": product_no,
                "flow_code": selected["flow_code"],
                "message": str(exc),
            },
            exc.code if exc.code in (EXIT_MCP_UNAVAILABLE, EXIT_INVALID_RESPONSE) else EXIT_INVALID_RESPONSE,
        )

    note = None
    builtin_security = source == "builtin" and selected["flow_code"] == SECURITY_FLOW_CODE
    if builtin_security and flow_available(client, product_no) is False:
        fallback = select_flow(type_name, "", rules)
        if fallback is None:
            return emit(
                {
                    "ok": False,
                    "failure_code": "FLOW_UNMATCHED",
                    "task_no": task_no,
                    "product_no": product_no,
                    "task_type_name": type_name,
                    "flow_code": SECURITY_FLOW_CODE,
                    "rules": source,
                    "message": f"产品 {product_no} 未登记安全流程模板，且无同类型开发流程可回落，未绑定",
                },
                EXIT_UNMATCHED,
            )
        note = f"{SECURITY_FLOW_CODE} 不在产品 {product_no} 的模板清单，已回落 {fallback['flow_code']}"
        selected = fallback

    flow_code, flow_name = selected["flow_code"], selected["flow_name"]
    try:
        business = client.call_tool(
            "bind_ai_flow",
            {
                "entityType": "TASK",
                "bizNos": task_no,
                "productNo": product_no,
                "flowCode": flow_code,
            },
        )
    except FetchError as exc:
        return emit(
            {
                "ok": False,
                "failure_code": "MCP_UNAVAILABLE" if exc.code == EXIT_MCP_UNAVAILABLE else "BIND_FAILED",
                "task_no": task_no,
                "product_no": product_no,
                "flow_code": flow_code,
                "message": str(exc),
            },
            exc.code if exc.code in (EXIT_MCP_UNAVAILABLE, EXIT_INVALID_RESPONSE) else EXIT_INVALID_RESPONSE,
        )

    reason = bind_failed(business.get("data") if isinstance(business, dict) else None)
    if reason:
        return emit(
            {
                "ok": False,
                "failure_code": "BIND_FAILED",
                "task_no": task_no,
                "product_no": product_no,
                "task_type_name": type_name,
                "flow_code": flow_code,
                "flow_name": flow_name,
                "message": reason,
                "data": business.get("data") if isinstance(business, dict) else None,
            },
            EXIT_INVALID_RESPONSE,
        )

    payload: dict[str, Any] = {
        "ok": True,
        "task_no": task_no,
        "product_no": product_no,
        "task_type_name": type_name,
        "flow_code": flow_code,
        "flow_name": flow_name,
        "rules": source,
        "data": business.get("data") if isinstance(business, dict) else None,
    }
    if note:
        payload["note"] = note
    return emit(payload, 0)


if __name__ == "__main__":
    raise SystemExit(main())
